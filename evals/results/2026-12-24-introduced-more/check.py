#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Check the rows of one or more manifests against bare clones of the projects.

    python3 -I check.py CLONES dev-1.json [MORE.json ...]

CLONES holds one bare clone per project, named OWNER__NAME.git. The check reads Git objects and nothing else.
Upstream code is data. Nothing here runs it.
"""
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
from scorer import slop_score

FIELDS = {"kind": str, "repo": str, "commit": str, "parent": str, "path": str, "before": str, "after": str,
          "lines": list, "cause": str, "test": str, "fix": str}
OURS = (HERE.name, "2026-12-24-introduced-frozen")
OID = re.compile(r"[0-9a-f]{40}")
REPO = re.compile(r"[A-Za-z0-9-]+/[A-Za-z0-9._-]+")
FIX_LINES, INTRODUCING_LINES, PER_PROJECT, WORDS = 40, 300, 5, 6
FIRST, LAST, INTRODUCED_FROM = "2025-01-01", "2026-11-30", "2024-01-01"


class Clone:
    def __init__(self, folder):
        self.folder = folder

    def text(self, *args):
        """Run one Git query, without a pager, a file monitor or replaced objects."""
        return slop_score._git(["--no-pager", "--no-replace-objects", "--no-optional-locks", "--literal-pathspecs",
                                "-c", "core.fsmonitor=false", "-C", str(self.folder), *args], Path.cwd())

    def is_ancestor(self, old, new):
        return self.text("merge-base", old, new).strip() == old

    def blob(self, commit, path):
        """Return the blob ID at a path, or None when the commit does not have it."""
        rows = self.text("ls-tree", commit, "--", path).split()
        return rows[2] if len(rows) > 2 and rows[1] == "blob" else None

    def date(self, commit):
        return self.text("log", "-1", "--format=%cI", commit).strip()[:10]


def sides(diff):
    """Return the added and removed line numbers of a patch without context."""
    added, removed = set(), set()
    for match in re.finditer(r"(?m)^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", diff):
        old, old_count, new, new_count = (int(value) if value else 1 for value in match.groups())
        removed.update(range(old, old + old_count))
        added.update(range(new, new + new_count))
    return added, removed


def words(text):
    return re.findall(r"[a-z0-9]+", text.lower())


def runs(text):
    found = words(text)
    return {tuple(found[start:start + WORDS]) for start in range(len(found) - WORDS + 1)}


def module_name(path):
    """Return the file name, with .cjs and .mjs read as .js, and .cts and .mts as .ts."""
    return re.sub(r"\.[cm](?=[jt]s$)", ".", Path(path).name)


def used_before(studies):
    """Yield the text of every file in the older studies, to look for project names.

    Study folders start with their date. A later study may name these projects, and that is not a problem.
    The folders in OURS belong to this collection.
    """
    for study in sorted(studies.iterdir()):
        if study.is_dir() and study.name not in OURS and study.name[:10] <= HERE.name[:10]:
            for path in sorted(study.rglob("*")):
                if path.is_file():
                    yield path, path.read_bytes().decode("utf-8", "ignore").lower()


def check(row, clone):
    problems = []

    def want(condition, message):
        if not condition:
            problems.append(message)

    commit, parent, fix, path = row["commit"], row["parent"], row["fix"], row["path"]
    want(clone.text("rev-parse", commit + "^1").strip() == parent, "parent is not the first parent")
    want(clone.blob(parent, path) == row["before"], "before is not the blob at the parent")
    want(clone.blob(commit, path) == row["after"], "after is not the blob at the commit")
    want(clone.is_ancestor(commit, fix + "^1"), "commit is not an ancestor of the fix")
    want(fix in clone.text("rev-list", "--first-parent", "HEAD").split(), "fix is not on the first-parent history")
    want(FIRST <= clone.date(fix) <= LAST, "fix is outside the window")
    want(clone.date(commit) >= INTRODUCED_FROM, "commit is too old")

    introducing = clone.text("diff", "--no-ext-diff", "--no-textconv", "--no-renames", "-U0", parent, commit, "--", path)
    added, removed = sides(introducing)
    want(len(added) + len(removed) <= INTRODUCING_LINES, "introducing change is too large")
    want(row["lines"] and set(row["lines"]) <= added, "a labelled line is not on the added side")
    want(row["lines"] == sorted(set(row["lines"])), "lines are not sorted and unique")

    changed = clone.text("diff-tree", "-r", "--no-renames", "--name-only", fix + "^1", fix).splitlines()
    want(row["test"] in changed and clone.blob(fix, row["test"]), "the fix does not add or change the test")
    # The file may have moved since, or changed from .js to .cjs. Blame says which of its lines the introducing commit wrote.
    owned = False
    for candidate in changed:
        if module_name(candidate) != module_name(path):
            continue
        if candidate == row["test"] or not clone.blob(fix + "^1", candidate):
            continue
        fixed_added, fixed_removed = sides(
            clone.text("diff", "--no-ext-diff", "--no-textconv", "--no-renames", "-U0", fix + "^1", fix, "--", candidate))
        want(len(fixed_added) + len(fixed_removed) <= FIX_LINES, "the fix is too large")
        for number in sorted(fixed_removed):
            line = clone.text("blame", "-w", "-M", "-C", "-s", "-l", "--since=2023-12-31", "-L", f"{number},{number}",
                              fix + "^1", "--", candidate)
            owned = owned or line.lstrip("^").startswith(commit[:39])
    want(owned, "the fix changes no line that the introducing commit wrote")

    copied = runs(row["cause"]) & runs("\n".join([
        clone.text("log", "-1", "--format=%B", commit), clone.text("log", "-1", "--format=%B", fix), introducing,
        clone.text("diff", "--no-ext-diff", "--no-textconv", "--no-renames", "-U3", parent, commit),
        clone.text("diff", "--no-ext-diff", "--no-textconv", "--no-renames", "-U3", fix + "^1", fix)]))
    want(not copied, "the cause repeats six words: " + "; ".join(" ".join(run) for run in sorted(copied)[:2]))
    return problems


def main(argv):
    if len(argv) < 3:
        print("usage: python3 -I check.py CLONES MANIFEST [MANIFEST ...]", file=sys.stderr)
        return 2
    rows = [row for name in argv[2:] for row in json.loads(Path(name).read_text("utf-8"))]
    failures = []
    for index, row in enumerate(rows):
        shape = (set(row) == set(FIELDS) and all(type(row[name]) is kind for name, kind in FIELDS.items())
                 and all(OID.fullmatch(row[name]) for name in ("commit", "parent", "before", "after", "fix"))
                 and REPO.fullmatch(row["repo"]) and row["kind"] == "introduce"
                 and all(type(line) is int and line > 0 for line in row["lines"]))
        if not shape:
            failures.append(f"row {index}: wrong fields or types")
    if failures:
        print("\n".join(failures))
        return 1

    projects = sorted({row["repo"] for row in rows})
    missing = [name for name in projects if not (Path(argv[1]) / (name.replace("/", "__") + ".git")).is_dir()]
    if missing:
        print("Missing clones. Run:", file=sys.stderr)
        for name in missing:
            print(f"  git clone --bare --single-branch --shallow-since=2023-10-01 https://github.com/{name}.git "
                  f"{Path(argv[1]) / (name.replace('/', '__') + '.git')}", file=sys.stderr)
        return 2

    keys = [(row["repo"], row["commit"], row["path"]) for row in rows]
    failures += [f"duplicate row: {key}" for key in sorted({key for key in keys if keys.count(key) > 1})]
    failures += [f"{name}: more than {PER_PROJECT} cases" for name in projects
                 if sum(row["repo"] == name for row in rows) > PER_PROJECT]
    studies = HERE.parent
    if studies.name == "results" and studies.parent.name == "evals":
        for path, text in used_before(studies):
            failures += [f"{name} already appears in {path.relative_to(studies)}" for name in projects if name.lower() in text]
    else:
        print("This folder is not in evals/results, so nothing checked whether an earlier study used these projects.")

    def examine(row):
        try:
            return check(row, Clone(Path(argv[1]) / (row["repo"].replace("/", "__") + ".git")))
        except slop_score.GitError as error:
            return [str(error)]

    with ThreadPoolExecutor(4) as pool:
        for index, problems in enumerate(pool.map(examine, rows)):
            row = rows[index]
            label = f'{row["repo"]}@{row["commit"][:12]} {row["path"]}'
            failures += [f"{label}: {problem}" for problem in problems]
            print(("FAIL " if problems else "ok   ") + label)
    print("\n".join(failures))
    print(f"{len(rows)} cases from {len(projects)} projects, {len(failures)} problems")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
