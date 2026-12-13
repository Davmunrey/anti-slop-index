# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Replay labelled JavaScript and TypeScript fixes from local Git objects."""
import argparse
import hashlib
import json
import re
import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
from scorer import pr_tree, repo_graph, slop_score, verify_compare, verify_history

EXPRESS = runpy.run_path(str(HERE.parent / "2026-12-13-express/check.py"))
git, REVIEW = EXPRESS["git"], EXPRESS["REVIEW"]
DIGEST = "59c5fad651ccf85fc4342876c49f1587cb156d549d88e984afa7ca656bce222a"
REPOS = {"eslint/eslint": "eslint", "vitejs/vite": "vite", "angular/angular": "angular",
         "vuejs/core": "vue", "nodejs/node": "node", "microsoft/vscode": "vscode"}
ERRORS = (OSError, ValueError, slop_score.GitError)


def manifest():
    with (HERE / "pairs.json").open("rb") as stream:
        raw = stream.read(128 * 1024 + 1)
    if len(raw) > 128 * 1024 or hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest() != DIGEST:
        raise ValueError
    rows = json.loads(raw)
    seen = set()
    for row in rows:
        key = row["repo"], row["commit"]
        if (key in seen or row["repo"] not in REPOS
                or not all(pr_tree._oid(row[k]) for k in ("commit", "parent", "before", "after"))
                or not pr_tree._path(row["path"]) or not row["path"].endswith((".ts", ".tsx", ".js"))
                or row["test"] is not None and not pr_tree._path(row["test"])
                or not row["lines"] or not all(type(n) is int and n > 0 for n in row["lines"])):
            raise ValueError
        seen.add(key)
    return rows


def source(root, path, commit, oid):
    tree = verify_compare._decode_tree(git(root, "--literal-pathspecs", "ls-tree", "-lz", "--full-tree",
                                           commit, "--", path))
    entry = tree.get(path)
    if not entry or entry["mode"] not in ("100644", "100755") or entry["sha"] != oid:
        raise ValueError
    # Verify size and Git identity on the original bytes before decoding.
    _, text = next(repo_graph._sources(root, {path: entry}))
    if text is None:
        raise ValueError
    return text


def inputs(folder, row):
    root = folder / ("large-" + REPOS[row["repo"]] + ".git")
    commit, parent, test = row["commit"], row["parent"], row["test"]
    if git(root, "rev-parse", "--verify", "--end-of-options", commit + "^1").strip() != parent:
        raise ValueError
    if test and git(root, "--literal-pathspecs", "diff-tree", "--no-ext-diff", "--no-textconv", "--no-renames",
                    "--name-only", "-z", "-r", parent, commit, "--", test) != test + "\0":
        raise ValueError
    old = source(root, row["path"], parent, row["before"])
    new = source(root, row["path"], commit, row["after"])
    # Compare verified blobs, including files beyond the local review's line limit.
    patch = git(root, "diff", "--no-ext-diff", "--no-textconv", "--no-color", "--diff-algorithm=myers",
                "--indent-heuristic", "--inter-hunk-context=0", "-U0", row["before"], row["after"])
    removed, added = set(), set()
    old_count, new_count = len(old.splitlines()), len(new.splitlines())
    for hunk in re.finditer(r"(?m)^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", patch):
        a, n, b, m = map(int, hunk.groups("1"))
        if (n and not a) or (m and not b) or a + n > old_count + 1 or b + m > new_count + 1:
            raise ValueError
        removed.update(range(a, a + n))
        added.update(range(b, b + m))
    if not set(row["lines"]) <= removed:
        raise ValueError
    return old, new, added


def evaluate(folder, row):
    case = {"repo": row["repo"], "commit": row["commit"], "no_target": False}
    try:
        old, new, added = inputs(folder, row)
    except ERRORS:
        return dict(case, error="unverified pair", original={"error": "unavailable"},
                    reference={"error": "unavailable"})
    suffix = row["path"].rsplit(".", 1)[1]
    return dict(case, original=REVIEW["inspect"](suffix, old, set(row["lines"])),
                reference=REVIEW["inspect"](suffix, new, added))


def summarize(cases):
    counts = REVIEW["summarize"](cases)
    # Separate the disappearance of a target rule from unrelated warnings on a fix.
    counts["target_only"] = 0
    for case in cases:
        original, fixed = case["original"], case["reference"]
        if "error" in original or "error" in fixed:
            continue
        remaining = {rule for _, rule, _ in fixed["edit"] + fixed["other"]}
        counts["target_only"] += any(rule not in remaining for _, rule, _ in original["edit"])
    return counts


def run(folder):
    cases = [evaluate(folder, row) for row in manifest()]
    projects = {repo: summarize([case for case in cases if case["repo"] == repo]) for repo in REPOS}
    return {"digest": DIGEST, "totals": summarize(cases), "projects": projects, "cases": cases}


def reverts(folder):
    """Test retrieval with known reversals. Score this separately from defect detection."""
    cases = []
    for row in manifest():
        inputs(folder, row)
        repo, commit = row["repo"], row["commit"]
        root = folder / ("large-" + REPOS[repo] + ".git")

        def read(*args, directory=root):
            return git(directory, *args)

        pair = row["after"], row["before"]
        back = verify_history.review(commit, {row["path"]: pair}, read)
        forward = verify_history.review(commit, {row["path"]: pair[::-1]}, read)
        cases.append({"repo": repo, "commit": commit, "limited": back["limited"] or forward["limited"],
                      "suggestion": bool(back["matches"]), "control": bool(forward["matches"]),
                      "exact": any(m["test"] == row["test"] and m["commit"] == commit for m in back["matches"])})
    return {"digest": DIGEST, "cases": cases,
            "totals": {key: sum(c[key] for c in cases) for key in ("suggestion", "exact", "control", "limited")}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--reversals", action="store_true", help="Measure test retrieval for exact reversals.")
    args = parser.parse_args()
    if not args.reversals and not REVIEW["verify"].inspect_types("sample.ts", "function sample() { return 1 }"):
        print("Install ast-grep-py and set ANTI_SLOP_AST=1.", file=sys.stderr)
        return 2
    try:
        report = reverts(args.folder) if args.reversals else run(args.folder)
    except ERRORS:
        print("Check the pinned manifest and local Git objects.", file=sys.stderr)
        return 2
    print(json.dumps(report, sort_keys=True))
    return 2 if report["totals"].get("unavailable") else 0


if __name__ == "__main__":
    raise SystemExit(main())
