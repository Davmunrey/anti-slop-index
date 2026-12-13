# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Check examples and selected neighbors across two immutable PR snapshots."""
import json
import time
from itertools import islice
from pathlib import PurePosixPath

from . import behavior_trace, business, business_imports, pr_tree
from .business import MANIFEST
from .verify_calls import _module

MAX_NEIGHBORS = 512
MAX_FALLBACKS = 64
MAX_PRIOR = 32
NEIGHBOR_BYTES = 3 * 1024 * 1024
PRIOR_BYTES = 1536 * 1024


def _manifest(read, tree, result, label):
    if MANIFEST not in tree:
        return {}
    data = read({MANIFEST: tree[MANIFEST]}).get(MANIFEST)
    if data is not None:
        try:
            return business.parse(data)
        except ValueError:
            pass
    result.setdefault("error", f"Cannot read valid {label} examples. Check anti-slop.contracts.json.")
    return {}


def _inputs(groups):
    return {business.input_key(case) for items in groups.values() for _, case in items}


def _examples(read, head, base, reports, result):
    original = _manifest(read, base, result, "base")
    imports = business_imports.Imports(read, head, base, reports)
    python_changes = any(name.endswith(".py") for name in reports)
    reviewed = set()
    outcomes = {}
    for label in ("Base", "Proposed"):
        if label == "Base":
            groups = {name: items for name, items in original.items()
                      if name in reports or (python_changes and name.endswith(".py"))}
            outcomes = {number: "unknown" for name, items in groups.items() if name in reports for number, _ in items}
            if any(name in base and name not in head for name in original):
                result.setdefault("error", "A target of a base example is missing. Check renamed or deleted files.")
        else:
            if MANIFEST not in reports:
                break
            if MANIFEST not in head:
                result.setdefault("error", "Missing anti-slop.contracts.json. Check the deleted or renamed policy.")
                break
            groups = _manifest(read, head, result, "proposed")
            if groups:
                result["removed_examples"] = len(_inputs(original) - _inputs(groups))

        # Each manifest names at most 64 files. Check the original expectations
        # first, even if this PR replaces them or its proposed manifest is invalid.
        data = read({name: head[name] for name in groups if name in head})
        for name, items in groups.items():
            direct = name if name in reports else MANIFEST if label == "Proposed" else None
            if name not in data:
                result.setdefault("error", f"Cannot read the target of {label.lower()} example {items[0][0]}. "
                                           "Check the path, encoding and 128 KiB limit.")
                continue
            selectors = {}
            for number, case in items:
                key = business.input_key(case), json.dumps(case["expected"])
                if key in reviewed:
                    continue
                linked = None
                if name.endswith(".py") and b"import" in data[name]:
                    function = case["function"]
                    if function not in selectors:
                        selectors[function] = imports.select(name, data[name], function, direct)
                    linked = selectors[function]
                if not direct and not linked:
                    continue
                owner, predict = linked or (direct, None)
                reviewed.add(key)
                if owner not in head:
                    result.setdefault("error", "A business example depends on a removed file. Check its imports.")
                    outcomes[number] = "unknown"
                    continue
                checked = business.apply(reports[owner], data[name], [(number, case)], origin=label,
                                         target=name if owner == MANIFEST else None, predictor=predict)
                if label == "Base":
                    outcomes.update(checked)
    if outcomes:
        result["base_examples"] = [dict(case=n, result=outcomes[n]) for n in sorted(outcomes)]
    result["examples"] = sum(r.get("examples_checked", 0) for r in reports.values())


def _prioritize(calls, paths, active, candidates):
    resolve = calls._resolver(paths)
    imports = {resolve(name, call) for name in active for call in calls.files[name][1]}
    parents = {name.rpartition("/")[0] for name in active}
    stems = {PurePosixPath(name).stem for name in active}
    tests = {pattern.format(stem) for stem in stems for pattern in ("test_{}.py", "{}_test.py")}

    def rank(path):
        parent, _, name = path.rpartition("/")
        return (path not in imports, name not in tests, parent not in parents,
                not (name.startswith("test_") or name.endswith("_test.py")), path)

    return sorted(candidates, key=rank)


def _select(names, tree, count, budget, other=None):
    selected = {}
    for name in names:
        size = tree[name][1]
        if other is not None:
            size = max(size, other[name][1])
        if size <= min(pr_tree.MAX_BLOB_BYTES, budget):
            selected[name] = tree[name]
            budget -= size
            if len(selected) == count:
                break
    return selected


def _keep_collisions(paths, reports, modules):
    # A missing read must not turn an ambiguous import into a unique match.
    # Preserve names of omitted aliases, without attributing any symbols to them.
    roots = {_module(PurePosixPath(name)) for name in modules.keys() | reports.keys() if name.endswith(".py")}
    keys = roots | {PurePosixPath("src") / path for path in roots}
    keys.update(path.relative_to("src") for path in roots if path.parts and path.parts[0] == "src")
    for path in paths - reports.keys() - modules.keys():
        if _module(PurePosixPath(path)) in keys:
            modules[path] = b""


def _python(read, head, base, files, reports, calls, result):
    paths = {name for name in head if name.endswith(".py")}
    active = paths.intersection(calls.files, reports)
    if not active:
        return
    candidates = {name for name in paths - reports.keys() if head[name] == base.get(name)}
    result["eligible"] = len(candidates)
    modified = {name for name in active if name in base and base[name] != head[name]}
    # An edited test can retain an assertion even when every Python file changed.
    if not candidates and (len(modified) < 2 or not any(map(behavior_trace.is_test, modified))):
        return
    prior = _select(sorted(modified), base, MAX_PRIOR, min(PRIOR_BYTES, calls.remaining), head)
    before = read(prior)
    after = read({name: head[name] for name in before})
    budget = min(NEIGHBOR_BYTES, calls.remaining - sum(map(len, before.values())))
    ordered = _prioritize(calls, paths, active, candidates)
    modules = read(_select(ordered, head, MAX_NEIGHBORS, budget), neighbors=True)
    result["read"] = len(modules)
    result["limited"] = len(modules) < len(candidates) or len(after) < len(modified)
    _keep_collisions(paths, reports, modules)
    if candidates:
        result["calls"] = calls.compare_context(files, modules, before)
    if calls.fenced_examples:
        result["fenced_examples"] = calls.fenced_examples
    if calls.context_unparsed:
        result["unparsed"] = calls.context_unparsed
        result["sampled"] = result["limited"]
        result["limited"] = True
    result["assertions"] = behavior_trace.check_regressions(files, modules, before, after)


def _ts_imports(active, paths):
    """Prioritize actual import statements when the full inventory will not fit."""
    from .verify_ts_calls import _resolve
    from ast_grep_py import SgRoot

    by_name = {path: path for path in paths}
    for path, data in active.items():
        # ReviewInputs keeps only files already accepted by this parser.
        root = SgRoot(data.decode("utf-8-sig"), "typescript").root()
        for statement in root.named_children():
            if statement.kind() == "import_statement":
                source = statement.field("source")
                if source:
                    yield _resolve(path, source.text()[1:-1], by_name)


def _typescript(read, head, base, files, reports, active, result):
    from .verify_ts_calls import check
    paths = {name for name in head if name.endswith(".ts")}
    unchanged = {name for name in paths - reports.keys() if head[name] == base.get(name)}
    folders = {name.rpartition("/")[0] for name in active}
    imports = set()
    if len(unchanged) > MAX_NEIGHBORS or sum(head[p][1] for p in unchanged) > NEIGHBOR_BYTES:
        imports.update(_ts_imports(active, paths))
    ordered = sorted(unchanged, key=lambda p: (p not in imports, p.rpartition("/")[0] not in folders, p))
    prior = {name for name in active if name in base and name in head and base[name] != head[name]}
    before = read(_select(sorted(prior), base, MAX_PRIOR, PRIOR_BYTES))
    modules = read(_select(ordered, head, MAX_NEIGHBORS, NEIGHBOR_BYTES), neighbors=True)
    loaded = len(modules)
    # If an unresolved file could shadow an index module, preserve ambiguity.
    visible = modules.keys() | active.keys()
    for path in visible:
        rival = path[:-9] + ".ts" if path.endswith("/index.ts") else path[:-3] + "/index.ts"
        if rival in paths and rival not in visible:
            modules[rival] = b""
    count = check(files, modules, before, active)
    result["typescript"] = dict(read=loaded, eligible=len(unchanged), calls=count,
                                limited=loaded < len(unchanged) or len(before) < len(prior))


def run(get, read_many, sha, base, deadline, files, calls, *, on_snapshots=None):
    """Run after changed-file checks. Inputs are Git data, never local paths."""
    result = {"read": 0, "eligible": 0, "calls": 0, "assertions": 0,
              "examples": 0, "removed_examples": 0, "limited": False}
    reports = {item["file"]: item for item in files}

    def snapshot(commit):
        if deadline is not None and time.monotonic() >= deadline:
            raise TimeoutError
        return pr_tree.read_tree(get, commit)

    # Keep verified context only until the last consumer of this snapshot.
    # A missing read must not start a second series of individual retries.
    fetched = {}
    reserved = {}
    retries = MAX_FALLBACKS

    def fallback(route):
        nonlocal retries
        if not retries:
            raise OSError("Context retry budget exhausted.")
        retries -= 1
        return get(route)

    def read(entries, *, neighbors=False):
        if not neighbors:
            return pr_tree.read_blobs(get, read_many, entries, deadline)
        # One Git object may back several paths, even in different batches.
        # Each path still counts towards the selection budget.
        pending = {pair: name for name, pair in entries.items() if pair not in fetched}
        groups = iter(pending.items())
        while group := dict(islice(groups, pr_tree.MAX_PATHS)):
            blobs = pr_tree.read_blobs(fallback, read_many, {name: pair for pair, name in group.items()}, deadline)
            fetched.update((pair, blobs.get(name)) for pair, name in group.items())
        reserved.update(entries)
        return {name: fetched[pair] for name, pair in entries.items() if fetched[pair] is not None}

    def read_neighbors(entries):
        # Completed call checks keep first claim on the budget. The import
        # scan can reuse their work but cannot claim another full allowance.
        slots = MAX_NEIGHBORS - len(fetched)
        budget = NEIGHBOR_BYTES - sum(size for _, size in reserved.values())
        extra = {}
        pending = set()
        for name, pair in entries.items():
            if name in reserved or pair[1] > budget:
                continue
            if pair not in fetched and pair not in pending:
                if len(pending) >= slots:
                    continue
                pending.add(pair)
            extra[name] = pair
            budget -= pair[1]
        read(extra, neighbors=True)
        return {name: fetched[pair] for name, pair in entries.items()
                if name in reserved and fetched.get(pair) is not None}

    previous = head = None
    if on_snapshots is not None or MANIFEST in reports or any(name.endswith(business.SUFFIXES) for name in reports):
        try:
            previous = snapshot(base)
            head = snapshot(sha)
        except pr_tree._READ_ERRORS:
            result["error"] = "Could not read both repository trees. Retry or check the API and tree size limits."

    # A same-name module outside the diff can invalidate an apparent match.
    # Retain ordinary per-file checks even if the snapshot read failed.
    if calls is not None:
        calls.finish(files, inventory=head or ())
    if head is None:
        return result
    _examples(read, head, previous, reports, result)
    if any(name.endswith(".py") for name in reports):
        _python(read, head, previous, files, reports, calls, result)
    active = getattr(calls, "typescript", None)
    if active:
        _typescript(read, head, previous, files, reports, active, result)
    if on_snapshots is not None:
        on_snapshots(previous, head, read_neighbors, reserved.keys())
    return result
