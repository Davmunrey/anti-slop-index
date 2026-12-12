# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Check both metrics independently. A large file must not hide an untested command."""
import json
from pathlib import Path
import sys


def check(report, sources):
    if not report["meta"]["branch_coverage"]:
        raise ValueError("Run coverage with --branch")
    errors = []
    summaries = {path: data["summary"] for path, data in report["files"].items()}
    for missing in sorted(sources - summaries.keys()):
        errors.append(f"{missing} missing from coverage")
    for path, summary in [*summaries.items(), ("TOTAL", report["totals"])]:
        for unit, name in (("lines", "statements"), ("branches", "branches")):
            covered = summary["covered_" + unit]
            total = summary["num_" + name]
            if not total:
                continue
            result = f"{path} {unit} {covered}/{total} ({100 * covered / total:.2f}%)"
            if path == "TOTAL":
                print(result)
            if 10 * covered <= 9 * total:
                errors.append(result + " must exceed 90%")
    return errors


if __name__ == "__main__":
    # Archived responses under evals/results are input fixtures, some in Python.
    files = {path.as_posix() for folder in ("scripts", "scorer", "evals")
             for path in Path(folder).rglob("*.py")
             if path.parts[:2] not in {("evals", "results"), ("evals", "runs")}}
    problems = check(json.load(sys.stdin), files)
    for problem in problems:
        print(problem, file=sys.stderr)
    sys.exit(int(bool(problems)))
