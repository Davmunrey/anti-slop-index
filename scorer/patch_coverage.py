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
        files[path] = (executed - excluded, missing - excluded)
    return files


def _review(files, changes, root, includes, excludes):
    covered = total = unmeasured = 0
    for path, changed in sorted(changes.items()):
        if path.suffix != ".py":
            continue
        if includes and not any(directory in path.parents for directory in includes):
            continue
        if any(directory in path.parents for directory in excludes):
            continue
        # Escape control characters and legacy runner command prefixes in filenames.
        label = json.dumps(path.relative_to(root).as_posix()).replace("#", "\\u0023")
        if path not in files:
            print(f"Unmeasured  {label}")
            unmeasured += 1
            continue
        executed, missing = files[path]
        # Git has no line ranges for new, untracked files. Every reported line is new.
        if changed is not None:
            executed = executed & changed
            missing = missing & changed
        covered += len(executed)
        total += len(executed) + len(missing)
        if missing:
            print(f"Uncovered   {label}  " + ", ".join(f"L{line}" for line in sorted(missing)))
    ratio = f"{covered}/{total} ({100 * covered / total:.1f}%)" if total else "n/a"
    print(f"Changed Python lines in the report  {ratio}")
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
