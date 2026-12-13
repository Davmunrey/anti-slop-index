# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Review changed Python lines against a fresh coverage.py JSON report from the Git root."""
import argparse
import json
from pathlib import Path
import sys

from . import slop_score


def _unique(pairs):
    values = dict(pairs)
    if len(values) != len(pairs):
        raise ValueError
    return values


def _lines(values):
    if not isinstance(values, list) or any(type(n) is not int or n < 1 for n in values):
        raise ValueError
    lines = set(values)
    if len(lines) != len(values):
        raise ValueError
    return lines


def _read(report, root):
    if not report.is_file():
        raise OSError
    with report.open(encoding="utf-8") as stream:
        data = json.load(stream, object_pairs_hook=_unique)
    if not isinstance(data, dict) or not isinstance(data.get("files"), dict):
        raise ValueError
    files = {}
    for name, row in data["files"].items():
        # Report keys are labels. Never open source paths supplied by the report.
        path = root / name
        if not name or "\0" in name or ".." in path.parts or path in files or not isinstance(row, dict):
            raise ValueError
        executed = _lines(row.get("executed_lines"))
        missing = _lines(row.get("missing_lines"))
        excluded = _lines(row.get("excluded_lines", []))
        if executed & missing:
            raise ValueError
        files[path] = (executed - excluded, missing - excluded, excluded)
    return files


def _ratio(covered, total):
    if not total:
        return "n/a"
    percentage = f"{100 * covered / total:.1f}%"
    if 0 < covered < total:
        # A single miss in a large patch can round to 100.0%.
        percentage = {"100.0%": ">99.9%", "0.0%": "<0.1%"}.get(percentage, percentage)
    return f"{covered}/{total} ({percentage})"


def _review(files, changes, root, includes, excludes):
    in_scope = unmeasured = untracked = 0
    covered = total = excluded_count = unlisted = 0
    for path, changed in sorted(changes.items()):
        if path.suffix != ".py":
            continue
        if includes and not any(directory in path.parents for directory in includes):
            continue
        if any(directory in path.parents for directory in excludes):
            continue
        in_scope += 1
        # Escape control characters and legacy runner command prefixes in filenames.
        label = json.dumps(path.relative_to(root).as_posix()).replace("#", "\\u0023")
        if path not in files:
            print(f"Unmeasured  {label}")
            unmeasured += 1
            continue
        executed, missing, excluded = files[path]
        # Git has no line ranges for new, untracked files. Every reported line is new.
        if changed is None:
            untracked += 1
        else:
            executed = executed & changed
            missing = missing & changed
            excluded = excluded & changed
            # Comments and continuation lines may have no individual report entry.
            unlisted += len(changed) - len(executed) - len(missing) - len(excluded)
        excluded_count += len(excluded)
        covered += len(executed)
        total += len(executed) + len(missing)
        if missing:
            print(f"Uncovered   {label}  " + ", ".join(f"L{line}" for line in sorted(missing)))
    if in_scope:
        print(f"Changed Python files in the report  {in_scope - unmeasured}/{in_scope}")
    else:
        print("No changed Python files in scope.")
    print(f"Changed Python lines in the report  {_ratio(covered, total)}")
    if excluded_count:
        print(f"Changed lines excluded from coverage  {excluded_count}")
    if unlisted:
        print(f"Tracked changes without a line entry in reported files  {unlisted}")
    if untracked:
        print(f"Untracked files counted from report entries only  {untracked}")
    if unmeasured:
        print(f"Incomplete coverage. {unmeasured} changed Python file(s) missing from the report.")
        return 2
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="slop-code coverage", description=__doc__,
        epilog="Regenerate the report after editing. This command cannot detect stale data. "
               "Gaps are advisory. Exit 0 for measured changes or 2 for missing files and errors.")
    parser.add_argument("--base", required=True, metavar="REF", help="Git reference to compare from the common ancestor.")
    for flag in ("include", "exclude"):
        parser.add_argument("--" + flag, metavar="DIR", action="append", default=[], type=Path,
                            help=f"Repeat to {flag} directories relative to the Git root.")
    parser.add_argument("report", metavar="coverage.json", type=Path)
    args = parser.parse_args(argv)
    if not args.base.strip() or args.base.startswith("-"):
        parser.error("--base must name a Git reference")
    try:
        cwd = Path.cwd()
        root = Path(slop_score._git(["rev-parse", "--show-toplevel"], cwd).strip()).resolve()
        changes = slop_score.changed_lines(args.base, cwd)
        includes = [root / path for path in args.include]
        excludes = [root / path for path in args.exclude]
        if any(".." in path.parts or not path.is_relative_to(root) for path in includes + excludes):
            parser.error("Choose directories inside this repository.")
        if any(not directory.is_dir() for directory in includes):
            parser.error("Each --include directory must exist.")
        files = _read(args.report, root)
        return _review(files, changes, root, includes, excludes)
    except slop_score.GitError:
        message = "Check that Git is installed and the repository has both the base and its shared history with HEAD."
    except (OSError, ValueError, RecursionError, RuntimeError):
        message = "Cannot match the report to this checkout. Generate a fresh coverage.py JSON file from the Git root."
    print("slop-code coverage: " + message, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
