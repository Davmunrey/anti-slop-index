#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Check a manifest of changes with no known bug against bare clones of the projects.

    python3 -I check_controls.py CLONES controls-1.json dev-1.json [MORE.json ...]

The files after the controls are the cases of the same set. Each control must come from one of their projects.
The check reads Git objects and nothing else. Upstream code is data. Nothing here runs it.
"""
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check import INTRODUCING_LINES, OID, REPO, Clone, sides, slop_score

FIELDS = {"kind", "repo", "commit", "parent", "path", "before", "after"}
FIRST, LAST, END, NEAR = "2025-01-01", "2026-05-31", "2026-12-01T00:00:00Z", 3
# A line that says nothing on its own: brackets, comments, imports and the like. These may change later.
TRIVIAL = re.compile(r"^\s*([\[\](){};,]*|//.*|#(?!\[).*|/?\*.*|import .*|from .* import .*|use .*;|package .*"
                     r"|else\s*[:{]?|\}\s*else\s*\{|return;?|pass|try\s*[:{])\s*$")
BUG = re.compile(r"\b(fix(e[sd]|ing)?|bug(fix)?|regress(ion|ed)?|crash(es|ed|ing)?|panic(s|ked)?|leak(s|ed|ing)?|deadlock"
                 r"|race|incorrect(ly)?|wrong(ly)?|broken|breaks|infinite loop|[A-Za-z]+(Error|Exception))\b", re.I)


def check(row, clone):
    problems = []

    def want(condition, message):
        if not condition:
            problems.append(message)

    commit, parent, path = row["commit"], row["parent"], row["path"]
    want(clone.text("rev-parse", commit + "^1").strip() == parent, "parent is not the first parent")
    want(clone.blob(parent, path) == row["before"], "before is not the blob at the parent")
    want(clone.blob(commit, path) == row["after"], "after is not the blob at the commit")
    want(FIRST <= clone.date(commit) <= LAST, "commit is outside the window")
    end = clone.text("rev-list", "--first-parent", "-1", "--until=" + END, "HEAD").strip()
    want(clone.is_ancestor(commit, end), "commit is not on the default branch")

    added, removed = sides(clone.text("diff", "--no-ext-diff", "--no-textconv", "--no-renames", "-U0",
                                      parent, commit, "--", path))
    want(len(added) + len(removed) <= INTRODUCING_LINES, "change is too large")
    source = clone.text("show", f"{commit}:{path}").split("\n")
    real = {number for number in added if number <= len(source) and not TRIVIAL.match(source[number - 1])}
    want(real, "the change adds no line of code")

    blame = clone.text("blame", "-w", "-s", "--porcelain", f"{parent}..{end}", "--", path)
    owners = [(match[1], int(match[2])) for match in re.finditer(r"(?m)^([0-9a-f]{40}) (\d+) \d+", blame)]
    want(real <= {number for owner, number in owners if owner == commit}, "a line of the change was replaced later")
    ours = [index for index, (owner, _) in enumerate(owners) if owner == commit]
    neighbours = {owners[index][0] for own in ours for index in range(max(0, own - NEAR), min(len(owners), own + NEAR + 1))}
    for other in sorted(neighbours - {commit, parent}):
        want(not clone.is_ancestor(commit, other) or not BUG.search(clone.text("log", "-1", "--format=%B", other)),
             f"a later fix wrote a line within {NEAR} lines: {other[:12]}")
    return problems


def main(argv):
    if len(argv) < 4:
        print("usage: python3 -I check_controls.py CLONES CONTROLS CASES [CASES ...]", file=sys.stderr)
        return 2
    rows = json.loads(Path(argv[2]).read_text("utf-8"))
    cases = [row for name in argv[3:] for row in json.loads(Path(name).read_text("utf-8"))]
    known, projects = {(row["repo"], row["commit"]) for row in cases}, {row["repo"] for row in cases}
    failures = []
    for index, row in enumerate(rows):
        if (set(row) != FIELDS or row["kind"] != "control" or not REPO.fullmatch(row["repo"])
                or not all(OID.fullmatch(row[name]) for name in ("commit", "parent", "before", "after"))):
            failures.append(f"row {index}: wrong fields or types")
        elif row["repo"] not in projects or (row["repo"], row["commit"]) in known:
            failures.append(f"row {index}: project without cases, or a commit that introduced a bug")
    keys = [(row.get("repo"), row.get("commit")) for row in rows]
    failures += [f"duplicate row: {key}" for key in sorted({key for key in keys if keys.count(key) > 1})]
    if failures:
        print("\n".join(failures))
        return 1

    def examine(row):
        try:
            return check(row, Clone(Path(argv[1]) / (row["repo"].replace("/", "__") + ".git")))
        except slop_score.GitError as error:
            return [str(error)]

    with ThreadPoolExecutor(4) as pool:
        for index, problems in enumerate(pool.map(examine, rows)):
            row = rows[index]
            failures += [f'{row["repo"]}@{row["commit"][:12]} {row["path"]}: {problem}' for problem in problems]
    print("\n".join(failures))
    print(f"{len(rows)} controls from {len({row['repo'] for row in rows})} projects, {len(failures)} problems")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
