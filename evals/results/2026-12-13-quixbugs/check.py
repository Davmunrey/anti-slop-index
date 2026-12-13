# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Compare paired QuixBugs revisions from a local Git object database."""
import argparse
import hashlib
import json
import re
import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
from scorer import repo_graph, verify_compare

REVIEW = runpy.run_path(str(HERE.parent / "2026-12-13-humanevalpack/check.py"))
REVISION = "4257f44b0ff1181dedaedee6a447e133219fcebf"
# SHA-256 over the sorted paths, object IDs and sizes, then the contents in that order.
INVENTORY = "19a1b37bea9f90817929b950a07e3db118c933a0d160b56762eb5e1ad644262d"
PACKET = "4d06d67d42186d26cc4916aad2e41c92e2f41900d9b8fdfe566ab51e0ba1c0a3"
TASKS = 40
LANGUAGES = (("Python", "py"), ("Java", "java"))


def inventory(tree):
    # Only the corrected Java folder lists exactly the shared algorithms.
    names = sorted(path.split("/")[1][:-5] for path in tree
                   if re.fullmatch(r"correct_java_programs/[A-Z0-9_]{1,64}\.java", path))
    if len(names) != TASKS:
        raise ValueError
    pairs = []
    for language, suffix in LANGUAGES:
        for name in names:
            stem = name.lower() if suffix == "py" else name
            pairs.append((language, suffix, name, f"{language.lower()}_programs/{stem}.{suffix}"))
    return pairs


def snapshots(root, tree, pairs):
    paths = sorted(prefix + path for _, _, _, path in pairs for prefix in ("", "correct_"))
    if any(tree.get(path, {}).get("mode") != "100644" for path in paths):
        raise ValueError
    manifest = [(name, tree[name]["sha"], tree[name]["size"]) for name in paths]
    if hashlib.sha256(json.dumps(manifest).encode()).hexdigest() != INVENTORY:
        raise ValueError
    # Reuse the repository reader's offline, bounded and hash-checked cat-file path.
    files = {}
    digest = hashlib.sha256()
    for path, source in repo_graph._sources(root, {name: tree[name] for name in paths}):
        if source is None:
            raise ValueError
        digest.update(source.encode())
        files[path] = tree[path]["sha"], source
    if digest.hexdigest() != PACKET:
        raise ValueError
    return files


def run(root):
    tree = verify_compare._decode_tree(repo_graph._git(root, "tree", REVISION))
    pairs = inventory(tree)
    files = snapshots(root, tree, pairs)
    groups = {language: [] for language, _ in LANGUAGES}
    for language, suffix, task, path in pairs:
        before, original = files[path]
        after, reference = files["correct_" + path]
        removed, added = REVIEW["edits"](original, reference)
        groups[language].append({"task_id": task, "path": path, "before": before, "after": after,
                                 "no_target": not removed, "original": REVIEW["inspect"](suffix, original, removed),
                                 "reference": REVIEW["inspect"](suffix, reference, added)})
    return {"revision": REVISION, "languages": {name: REVIEW["summarize"](rows) for name, rows in groups.items()},
            "cases": groups}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repository", type=Path)
    args = parser.parse_args()
    if not REVIEW["verify"].inspect_types("sample.java", "class Sample {}"):
        print("Install ast-grep-py and set ANTI_SLOP_AST=1.", file=sys.stderr)
        return 2
    try:
        report = run(args.repository)
    except (OSError, ValueError):
        print(f"Expected local QuixBugs objects from {REVISION} and Git with --no-lazy-fetch.", file=sys.stderr)
        return 2
    print(json.dumps(report, sort_keys=True))
    return 2 if any(group["unavailable"] for group in report["languages"].values()) else 0


if __name__ == "__main__":
    raise SystemExit(main())
