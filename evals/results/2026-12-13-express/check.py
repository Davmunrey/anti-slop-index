# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Compare the JavaScript changes in 27 BugsJS/express fixes without executing them."""
import argparse
import hashlib
import json
import os
import re
import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
from scorer import pr_tree, repo_graph, review_diff, slop_score

REVIEW = runpy.run_path(str(HERE.parent / "2026-12-13-humanevalpack/check.py"))
TASKS = 27
# SHA-256 over JSON rows in task order, then over the original and fixed bytes of each pair.
INVENTORY = "c253440918f8b7c83583e3d900b8173a1555d527fb0121118ed83fb1763eb009"
PACKET = "b6fead02a66a101a96c496715e85ae1a20f6bbfccf14a33c6b6ce2e617b71b25"
ALIGNMENT = "3cd32271070a7239079da1169b2486c6739e346a82500770dba05334e4d759e4"


def git(root, *args):
    if repo_graph._OVERRIDES.intersection(os.environ):
        raise ValueError
    return slop_score._git(["--no-pager", "--no-lazy-fetch", "--no-replace-objects", "--no-optional-locks",
                            "-c", "core.fsmonitor=false", "-c", "protocol.allow=never",
                            "-C", str(root), *args], Path.cwd())


def inventory(root):
    tags = [f"refs/tags/Bug-{n}{suffix}^{{commit}}"
            for n in range(1, TASKS + 1) for suffix in ("", "-fix")]
    commits = git(root, "rev-parse", "--revs-only", "--end-of-options", *tags).splitlines()
    if len(commits) != len(tags) or not all(map(pr_tree._oid, commits)):
        raise ValueError
    rows = []
    for task in range(1, TASKS + 1):
        old, new = commits[2 * task - 2:2 * task]
        # Every fix modifies one regular JS file. Task 12 also edits package.json.
        raw = git(root, "diff-tree", "--no-ext-diff", "--no-textconv", "--no-renames", "--no-abbrev",
                  "-r", "-z", "--raw", old, new, "--", "*.js")
        match = re.fullmatch(r":100644 100644 ([0-9a-f]{40}) ([0-9a-f]{40}) M\0(lib/[a-z/]+\.js)\0", raw)
        if not match:
            raise ValueError
        rows.append((task, old, new, match[3], match[1], match[2]))
    if hashlib.sha256(json.dumps(rows).encode()).hexdigest() != INVENTORY:
        raise ValueError
    return rows


def snapshots(root, rows):
    # Read each pinned blob once. The shared reader checks the size, encoding and Git object ID.
    blobs = dict.fromkeys(oid for row in rows for oid in row[-2:])
    entries = {oid: {"sha": oid, "size": int(git(root, "cat-file", "-s", oid))} for oid in blobs}
    sources = dict(repo_graph._sources(root, entries))
    digest = hashlib.sha256()
    for row in rows:
        for oid in row[-2:]:
            if sources[oid] is None:
                raise ValueError
            digest.update(sources[oid].encode())
    if digest.hexdigest() != PACKET:
        raise ValueError
    return sources


def alignment(root, rows, sources):
    lines = []
    for task, _, _, _, before, after in rows:
        old, new = sources[before], sources[after]
        # Two files exceed the local diff line limit. Change only the alignment step.
        if max(len(old.splitlines()), len(new.splitlines())) > review_diff.MAX_LINES:
            patch = git(root, "diff", "--no-color", "--no-ext-diff", "--no-textconv", "--diff-algorithm=myers",
                        "--indent-heuristic", "--inter-hunk-context=0", "-U0", before, after)
            method, removed, added = "git", set(), set()
            hunks = re.finditer(r"(?m)^@@ -(\d{1,5})(?:,(\d{1,5}))? \+(\d{1,5})(?:,(\d{1,5}))? @@", patch)
            for hunk in hunks:
                start, count, target, total = map(int, hunk.groups("1"))
                removed.update(range(start, start + count))
                added.update(range(target, target + total))
        else:
            method = "local"
            removed, added = REVIEW["edits"](old, new)
        lines.append((task, method, sorted(removed), sorted(added)))
    if hashlib.sha256(json.dumps(lines).encode()).hexdigest() != ALIGNMENT:
        raise ValueError
    return lines


def run(root):
    rows = inventory(root)
    sources = snapshots(root, rows)
    lines = alignment(root, rows, sources)
    cases = []
    for task, old, new, path, before, after in rows:
        _, method, removed, added = lines[task - 1]
        cases.append({"task_id": task, "path": path, "before": before, "after": after,
                      "base_commit": old, "fix_commit": new, "diff": method, "no_target": not removed,
                      "removed": removed, "added": added,
                      "original": REVIEW["inspect"]("js", sources[before], set(removed)),
                      "reference": REVIEW["inspect"]("js", sources[after], set(added))})
    return {"inventory": INVENTORY, "packet": PACKET, "alignment": ALIGNMENT,
            "languages": {"JavaScript": REVIEW["summarize"](cases)}, "cases": {"JavaScript": cases}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repository", type=Path)
    args = parser.parse_args()
    if not REVIEW["verify"].inspect_types("sample.ts", "function sample() { return 1 }"):
        print("Install ast-grep-py and set ANTI_SLOP_AST=1.", file=sys.stderr)
        return 2
    try:
        report = run(args.repository)
    except (OSError, ValueError, slop_score.GitError):
        print("Expected pinned BugsJS/express tags and blobs and Git with --no-lazy-fetch.", file=sys.stderr)
        return 2
    print(json.dumps(report, sort_keys=True))
    return 0 if report["languages"]["JavaScript"]["checked"] == TASKS else 2


if __name__ == "__main__":
    raise SystemExit(main())
