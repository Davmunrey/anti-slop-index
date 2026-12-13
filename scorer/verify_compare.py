# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Review changed files between two local commits without checking out either version."""
import argparse
import hashlib
import json
import re
from pathlib import Path
from typing import NamedTuple

from . import (
    business,
    change_explain,
    impact as import_graph,
    pr_context,
    pr_tree,
    review_diff,
    slop_score,
    verify,
    verify_history,
)

MAX_FILES = 512
MAX_BYTES = 32 * 1024 * 1024
MAX_TREE = 100_000
_REV = re.compile(r"([A-Za-z0-9_][A-Za-z0-9_./-]{0,255})([~^][0-9]{0,5})?")
_REGULAR = {"100644", "100755"}
_ERRORS = (slop_score.GitError, OSError, ValueError, OverflowError)


def _git(*args):
    # Older Git versions must reject the command instead of fetching missing objects.
    return slop_score._git(["--no-lazy-fetch", "--no-replace-objects", "-c", "core.warnAmbiguousRefs=true",
                            *args], Path.cwd())


def _commit(revision):
    match = _REV.fullmatch(revision)
    if not match:
        raise ValueError
    name, suffix = match.groups()
    if not pr_tree._oid(name):
        # --verify alone can warn on an ambiguous branch/tag and still select one.
        name = _git("rev-parse", "--verify", "--symbolic-full-name", "--end-of-options", name).strip()
        if not (name == "HEAD" or name.startswith("refs/")):
            raise ValueError
    oid = _git("rev-parse", "--verify", "--end-of-options", name + (suffix or "") + "^{commit}").strip()
    if not pr_tree._oid(oid):
        raise ValueError
    return oid


def _tree(oid):
    return _decode_tree(_git("ls-tree", "--full-tree", "-rzl", oid))


def _decode_tree(raw):
    if len(raw.encode()) > 32 * 1024 * 1024 or raw.count("\0") > MAX_TREE or (raw and not raw.endswith("\0")):
        raise ValueError
    result = {}
    for entry in raw.split("\0")[:-1]:
        fields, path = entry.split("\t", 1)
        mode, kind, sha, size = fields.split()
        if (not pr_tree._path(path) or len(path.encode()) > 4096 or path in result or not pr_tree._oid(sha)
                or not ((kind == "commit" and mode == "160000" and size == "-")
                        or (kind == "blob" and mode in _REGULAR | {"120000"} and size.isdigit()))):
            raise ValueError
        result[path] = {"path": path, "type": kind, "mode": mode, "sha": sha,
                        "size": int(size) if size != "-" else None}
    return result


class _Objects:
    """Supply the PR context reader with local trees and verified raw blobs."""

    def __init__(self, trees):
        self.trees = {f"git/trees/{oid}?recursive=1": tree for oid, tree in trees.items()}
        self.sizes = {item["sha"]: item["size"] for tree in trees.values() for item in tree.values()
                      if item["mode"] in _REGULAR}
        self.remaining = MAX_BYTES
        self.context = {}

    def get(self, key):
        if key not in self.trees:
            raise ValueError
        return {"truncated": False, "tree": list(self.trees[key].values())}

    def blob(self, oid):
        size = self.sizes.get(oid)
        if size is None or size > min(self.remaining, verify.LIMIT):
            raise ValueError
        # Charge each changed path, even when we can reuse its verified bytes.
        self.remaining -= size
        if oid in self.context:
            return self.context[oid]
        data = _git("cat-file", "blob", oid).encode("utf-8", "surrogateescape")
        digest = hashlib.new("sha1", b"blob %d\0" % size + data, usedforsecurity=False)
        if len(data) != size or digest.hexdigest() != oid:
            raise ValueError
        if size <= pr_tree.MAX_BLOB_BYTES:
            self.context[oid] = data
        return data

    def read_many(self, ids):
        found = {}
        for oid in ids:
            try:
                found[oid] = self.context[oid] if oid in self.context else self.blob(oid)
            except _ERRORS:
                continue  # The PR reader accounts for missing neighbors and policy targets.
        return found


def _review(name, entry, objects, calls):
    if entry is None:
        return {"file": name, "tool": "deletion", "status": "removed", "findings": []}
    if entry["mode"] not in _REGULAR:
        return verify.unavailable(name, "Link or submodule.", "Review its target separately.")
    try:
        data = objects.blob(entry["sha"])
    except _ERRORS:
        return verify.unavailable(name, "Missing, oversized or unverified Git blob.",
                                  "Check local objects, the 2 MiB file limit and the 32 MiB read budget.")
    return verify.check_input(name, data, calls)


def _patch(name, before, after, objects):
    """Spend only the unused read budget. A missing diff does not change the verdict."""
    data = objects.context.get(after["sha"])
    if after["mode"] not in _REGULAR or data is None:
        return None
    previous = None
    if before is not None:
        if before["mode"] not in _REGULAR or before["size"] > review_diff.MAX_BLOB:
            return None
        previous = objects.read_many([before["sha"]]).get(before["sha"])
        if previous is None:
            return None
    try:
        old = previous.decode("utf-8") if previous is not None else None
        return review_diff.unified_patch(old, data.decode("utf-8"), name)
    except ValueError:
        return None


def _describe(name, before, after, objects):
    patch = None
    if after is None:
        status = "removed"
    elif (before and before["mode"] in _REGULAR and after["mode"] in _REGULAR
          and before["sha"] == after["sha"]):
        status = "mode"
    else:
        status = "added" if before is None else "modified"
        patch = _patch(name, before, after, objects)
    return dict(status=status, **change_explain.explain(name, status, patch))


class _Page(NamedTuple):
    # This plan lives for one invocation. Reuse its resolved base inventory.
    base: str
    heads: tuple
    old: dict
    names: tuple


def _page(number, base, *heads):
    """Align the changed paths of immutable snapshots without reading extra blobs."""
    if (not re.fullmatch(r"[1-9][0-9]{0,5}", number)
            or any(not pr_tree._oid(ref) or _commit(ref) != ref for ref in dict.fromkeys((base, *heads)))):
        raise ValueError
    old = _tree(base)
    live, deleted = set(), set()
    for head in dict.fromkeys(heads):
        new = old if head == base else _tree(head)
        live.update(name for name in new if old.get(name) != new[name])
        deleted.update(old.keys() - new.keys())
        del new  # Retain only the base tree while reading the next proposal.
    # Group potential callers and definitions. A deletion on one side and
    # a modification on the other share one slot among the live paths.
    ordered = sorted(live, key=lambda p: (p != business.MANIFEST, not p.endswith(business.SUFFIXES), p))
    ordered.extend(sorted(deleted - live))
    count = max(1, (len(ordered) + MAX_FILES - 1) // MAX_FILES)
    number = int(number)
    if number > count:
        raise ValueError
    start = (number - 1) * MAX_FILES
    names = tuple(ordered[start:start + MAX_FILES])
    info = {"number": number, "count": count, "size": len(names), "total": len(ordered)}
    return _Page(base, heads, old, names), info


def _display_page(info):
    print(f'Page {info["number"]} of {info["count"]} · {info["size"]} of {info["total"]} changed paths')
    if info["count"] > 1:
        print("Partial review. Keep the same commit IDs on every page. Check calls across pages manually.")


def compare(base, head, *, selection=None, impact=False, history=False):
    if selection is None:
        same_ref = base == head
        base = _commit(base)
        head = base if same_ref else _commit(head)
        old = _tree(base)
    else:
        if base != selection.base or head not in selection.heads:
            raise ValueError
        old = selection.old
    new = old if head == base else _tree(head)
    objects = _Objects({base: old, head: new})
    # A large deletion or directory move should not crowd live files out of the scan.
    live = [name for name in new if old.get(name) != new[name]]
    deleted = old.keys() - new.keys()
    if selection is None:
        names = (sorted(live) + sorted(deleted))[:MAX_FILES]
    else:
        names = [name for name in selection.names if old.get(name) != new.get(name)]
    calls = verify.ReviewInputs()
    files = [_review(name, new.get(name), objects, calls) for name in names]
    context = pr_context.run(objects.get, objects.read_many, head, base, None, files, calls)
    # Callers and examples must always take priority over optional diff details.
    for item in files:
        name = item["file"]
        item["change"] = _describe(name, old.get(name), new.get(name), objects)
    unscanned = len(live) + len(deleted) - len(files)
    removed = sum(item["status"] == "removed" for item in files)
    missing = sum(item["status"] == "incomplete" for item in files)
    total = sum(len(item["findings"]) for item in files)
    limited = bool(removed or context["limited"] or context["removed_examples"]
                   or context.get("typescript", {}).get("limited")
                   or any(r.get("level") or r.get("duplicates_limited") or r.get("calls_limited")
                          or r.get("edge_checks_limited") for r in files))
    if missing or unscanned or context.get("error"):
        status = "incomplete"
    elif total:
        status = "findings"
    elif not files:
        status = "unchanged"
    else:
        status = "limited" if limited else "passed"
    report = {"base": base, "head": head, "status": status, "limited": limited, "context": context,
              "files": files, "removed": removed, "unscanned": unscanned,
              "incomplete_count": missing, "finding_count": total}
    if history:
        changes = {name: (old[name]["sha"], new[name]["sha"]) for name in names
                   if name in new and name in old and new[name]["mode"] in _REGULAR
                   and old[name]["mode"] in _REGULAR and new[name]["sha"] != old[name]["sha"]}
        report["history"] = verify_history.review(base, changes, _git)
    if impact:
        report["impact"] = import_graph.analyze(old, new, names, objects.read_many, unscanned)
    return report


def _display_change(label, change, overview=None):
    location = f' at line {change["line"]}' if "line" in change else ""
    counts = f' (+{change["added"]}/-{change["removed"]})' if "added" in change else ""
    if overview and change_explain.repeats_overview(change, overview):
        print(f'  {label}{counts}')
        return
    print(f'  {label}{location}{counts} · {change["summary"]}')
    print(f'  Suggested check · {change["check"]}')


def _display(report):
    print(f'Local comparison · {report["base"][:12]} to {report["head"][:12]} · {report["status"]}')
    for item in report["files"]:
        if item["status"] == "removed":
            print(f'{json.dumps(item["file"])}  removed')
        else:
            verify.display(item)
        change = item["change"]
        _display_change("What changed", change)
        sections = change.get("sections", [])
        for index, part in enumerate(sections, 1):
            _display_change(change_explain.hunk_label(index, part), part, change)
        if change.get("sections_omitted"):
            print(f'  Showing {len(sections)} of {change["hunks"]} hunks. Inspect the rest in the diff.')
    context = report["context"]
    for language, counts in [("Python", context), ("TypeScript", context.get("typescript", {}))]:
        if counts.get("eligible") or counts.get("calls"):
            print(f'{language} context · {counts["read"]}/{counts["eligible"]} files · {counts["calls"]} calls')
    print(f'{context["assertions"]} assertions compared · {context["examples"]} examples checked · '
          f'{context["removed_examples"]} examples removed')
    for path in context.get("fenced_examples", []):
        print(f'{json.dumps(path)}  Parsed a fenced Python example separately from project code.')
    for path in context.get("unparsed", []):
        print(f'{json.dumps(path)}  Python context could not be parsed for call checks.')
    if context.get("error"):
        print(context["error"])
    if "history" in report:
        history = report["history"]
        print(f'History · {history["examined"]} single-parent changes checked')
        for match in history["matches"]:
            print(f'  {json.dumps(match["file"])} restores the version before {match["commit"][:12]}. '
                  f'Inspect the test changed with it at {json.dumps(match["test"])}.')
        if history["limited"]:
            print("  Partial history. Only the available portion of the last 32 first-parent commits was checked.")
    if "impact" in report:
        import_graph.display(report["impact"])
    if report["limited"]:
        print("Limited checks. Review omitted context, basic checks and deletions manually.")
    print(f'{len(report["files"])} paths · {report["finding_count"]} findings · '
          f'{report["incomplete_count"]} incomplete · {report["unscanned"]} skipped')


def main(argv=None):
    parser = argparse.ArgumentParser(prog="slop-code compare", description=__doc__,
                                     epilog="Requires local SHA-1 Git objects and Git with --no-lazy-fetch.")
    parser.add_argument("--base", required=True, metavar="REV")
    parser.add_argument("--head", required=True, metavar="REV")
    parser.add_argument("--against", metavar="REV", help="Compare a second PR head against the same base.")
    parser.add_argument("--page", metavar="N", help="Review one numbered page, starting at 1. "
                        "Use full commit IDs. Both proposals share the same pages.")
    parser.add_argument("--history", action="store_true",
                        help="Find exact file reversals in recent local history and suggest tests changed with them.")
    parser.add_argument("--impact", action="store_true",
                        help="Trace unchanged Python and JS/TS files that import changed modules.")
    parser.add_argument("--json", action="store_true", help="Output one report without source excerpts.")
    args = parser.parse_args(argv)
    selection = info = None
    if args.page is not None:
        heads = (args.head,) if args.against is None else (args.head, args.against)
        try:
            selection, info = _page(args.page, args.base, *heads)
        except _ERRORS:
            error = ("Cannot select this page. Start at page 1, use full 40-character lowercase commit IDs "
                     "and check all local Git trees.")
            print(json.dumps({"status": "incomplete", "error": error}) if args.json else error)
            return 2
    if args.against is not None:
        from . import compare_pair
        return compare_pair.main(args.base, args.head, args.against, args.json, selection=selection, info=info,
                                 impact=args.impact, history=args.history)
    try:
        report = compare(args.base, args.head, selection=selection, impact=args.impact, history=args.history)
    except _ERRORS:
        error = ("Cannot resolve both local commits and trees. Check refs for ambiguity, missing objects, "
                 "the 100,000-path tree limit and Git support for --no-lazy-fetch.")
        print(json.dumps({"status": "incomplete", "error": error}) if args.json else error)
        return 2
    if info:
        report["page"] = info
        if not args.json:
            _display_page(info)
    if args.json:
        print(json.dumps(report))
    else:
        _display(report)
    return {"incomplete": 2, "findings": 1}.get(report["status"], 0)
