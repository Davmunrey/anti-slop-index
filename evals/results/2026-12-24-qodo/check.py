# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Compare every Qodo label with the head of its pull request and write pins.json.

Needs git and network access to github.com. Files are read as data. Nothing from the
projects is checked out or run.
"""
import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from convert import problem, rows

SLACK = 3  # The default tolerance of slop-code bench.


def _plain(text):
    return re.sub(r"\s+", "", text)


def misfit(source, issue):
    """Return why a label does not fit the file it names, or None."""
    if source is None:
        return "file not in the pull request head"
    lines = source.split("\n")
    if issue["end_line"] > len(lines):
        return "lines past the end of the file"
    quoted = (re.sub(r"^\d+[:|]", "", _plain(x)).lstrip("+-")
              for x in (issue.get("problematic_code_snippet") or "").split("\n"))
    quoted = [x for x in quoted if len(x) > 8]
    near = _plain("".join(lines[max(0, issue["start_line"] - 1 - SLACK):issue["end_line"] + SLACK]))
    if quoted and not any(x in near for x in quoted):
        return "quoted code is not at the labelled lines"
    return None


def _git(folder, *args):
    return subprocess.run(["git", "-C", str(folder), *args], capture_output=True, check=False)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], allow_abbrev=False)
    parser.add_argument("dataset")
    parser.add_argument("mirrors", help="Folder for the bare Git mirrors.")
    args = parser.parse_args(argv)
    raw = Path(args.dataset).read_bytes()
    heads, excluded = {}, {}
    for case, issues in rows(raw.decode("utf-8")):
        repo, number = case.split("#")
        mirror, url = Path(args.mirrors) / (repo.replace("/", "--") + ".git"), f"https://github.com/{repo}"
        if not mirror.exists():
            mirror.mkdir(parents=True)
            for step in (("init", "-q", "--bare"), ("remote", "add", "origin", url),
                         ("config", "remote.origin.promisor", "true"),
                         ("config", "remote.origin.partialclonefilter", "blob:none")):
                _git(mirror, *step)
        ref = f"refs/pr/{number}"
        fetched = _git(mirror, "fetch", "-q", "--depth", "1", "--filter=blob:none", "origin",
                       f"+refs/pull/{number}/head:{ref}")
        if fetched.returncode:
            print(f"check: could not fetch {case}", file=sys.stderr)
            return 2
        heads[case] = _git(mirror, "rev-parse", ref).stdout.decode().strip()
        listed = set(_git(mirror, "ls-tree", "-r", "-z", "--name-only", ref).stdout.decode("utf-8", "replace").split("\0"))
        for index, issue in enumerate(issues, 1):
            if problem(issue):
                continue
            source = None
            if issue["file_path"] in listed:
                shown = _git(mirror, "show", f"{ref}:{issue['file_path']}")
                if shown.returncode:
                    print(f"check: could not read {case} {issue['file_path']}", file=sys.stderr)
                    return 2
                source = shown.stdout.decode("utf-8", "replace")
            reason = misfit(source, issue)
            if reason:
                excluded[f"{case}:{index}"] = reason
    pins = {"sha256": hashlib.sha256(raw).hexdigest(), "heads": heads, "excluded": excluded}
    (HERE / "pins.json").write_text(json.dumps(pins, indent=1) + "\n", encoding="utf-8")
    print(f"{len(heads)} pull requests pinned, {len(excluded)} labels excluded")
    return 0


if __name__ == "__main__":
    sys.exit(main())
