# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Suggest tests when a proposal exactly reverses a local change that touched tests."""
import re
from pathlib import PurePosixPath

from . import change_explain, pr_tree, slop_score

MAX_COMMITS = 32
MAX_PATHS = 4096
MAX_BYTES = 8 * 1024 * 1024
MAX_ASSOCIATIONS = 16_384
_AUXILIARY = {"fixture", "fixtures", "mock", "mocks", "snapshot", "snapshots"}
_REGULAR = {"100644", "100755"}
_ENTRY = re.compile(r":([0-7]{6}) ([0-7]{6}) ([0-9a-f]{40}) ([0-9a-f]{40}) ([AM])")
_ZERO = "0" * 40


def _window(base, git):
    raw = git("rev-list", "--first-parent", "--parents", f"--max-count={MAX_COMMITS}",
              "--end-of-options", base, "--")
    rows = [line.split() for line in raw.splitlines()]
    if not rows or len(rows) > MAX_COMMITS or len(raw) > 65536:
        raise ValueError
    expected = base
    seen = set()
    for row in rows:
        if not row or row[0] != expected or row[0] in seen or not all(pr_tree._oid(oid) for oid in row):
            raise ValueError
        seen.add(row[0])
        expected = row[1] if len(row) > 1 else None
    return rows, expected is not None


def _test_key(path):
    name = PurePosixPath(path).stem
    if name.endswith(("Test", "Tests", "Spec")):
        return re.sub(r"(Tests?|Spec)$", "", name).lower()
    if change_explain._TEST.search(path.lower()) or name.lower().startswith("test-"):
        stem = re.sub(r"^test[-_]", "", name.lower())
        return re.sub(r"[._](test|spec)$", "", stem)


def _tokens(stem):
    return "-" + re.sub(r"[-._]+", "-", stem) + "-"


def _choose(path, tests):
    """Prefer a matching stem, then whole filename tokens, then shared directories."""
    source = PurePosixPath(path)
    name = source.stem.lower()
    token = _tokens(name)
    parts = source.parent.parts
    best = winner = None
    for test, (stem, tokens, folders) in tests.items():
        depth = 0
        while depth < min(len(parts), len(folders)) and parts[depth] == folders[depth]:
            depth += 1
        score = (name == stem, token in tokens, depth)
        if best is None or score > best:
            best, winner = score, test
        elif score == best:
            winner = None
    return winner


def _matches(raw, changes):
    """Parse complete NUL-delimited raw metadata. Never use a path as a Git argument."""
    if raw.count("\0") > MAX_PATHS * 2 or (raw and not raw.endswith("\0")):
        raise ValueError
    parts = raw.split("\0")[:-1]
    if len(parts) % 2:
        raise ValueError
    tests, sources, seen = {}, [], set()
    for index in range(0, len(parts), 2):
        entry, path = parts[index:index + 2]
        item = _ENTRY.fullmatch(entry)
        if not item or not pr_tree._path(path) or len(path.encode()) > 4096 or path in seen:
            raise ValueError
        seen.add(path)
        old, new, before, after, status = item.groups()
        if ((status == "A") != (before == _ZERO) or (status == "A") != (old == "000000")
                or after == _ZERO or new == "000000"):
            raise ValueError
        if new not in _REGULAR or before == after or not change_explain.is_code(path):
            continue
        folders = PurePosixPath(path).parent.parts
        if any(part.lower().strip("_") in _AUXILIARY for part in folders):
            continue
        key = _test_key(path)
        if key is not None:
            tests[path] = key, _tokens(key), folders
        elif status == "M" and old in _REGULAR and changes.get(path) == (after, before):
            sources.append(path)

    # Report at most one test per file. A co-change suggests a test to inspect,
    # but does not establish that the test covers this source or still exists.
    if len(sources) * len(tests) > MAX_ASSOCIATIONS:
        raise ValueError
    for path in sorted(sources):
        test = _choose(path, tests)
        if test:
            yield path, test


def review(base, changes, git):
    """Compare (base blob, head blob) pairs to the reverse of first-parent edits."""
    report = {"examined": 0, "limited": False, "matches": []}
    if not changes:
        return report
    try:
        if not pr_tree._oid(base):
            raise ValueError
        rows, older = _window(base, git)
        report["limited"] = older or git("rev-parse", "--is-shallow-repository").strip() != "false"
        remaining = MAX_BYTES
        matched = set()
        for row in rows:
            if len(row) != 2:
                continue  # Merges and root commits have no unique parent to compare.
            commit, parent = row
            raw = git("diff-tree", "-r", "--raw", "--no-commit-id", "--no-abbrev", "--no-renames",
                      "--no-ext-diff", "--no-textconv", "--ignore-submodules=all", "--diff-filter=AM",
                      "-z", parent, commit, "--")
            remaining -= len(raw.encode())
            if remaining < 0:
                raise ValueError
            for path, test in _matches(raw, changes):
                if path not in matched:
                    report["matches"].append({"file": path, "commit": commit, "test": test})
                    matched.add(path)
            report["examined"] += 1
    except (slop_score.GitError, OSError, ValueError, OverflowError):
        report["limited"] = True
    return report
