# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Compare every Qodo label with its pull request at the commit in pins.json.

Downloads the labelled files from GitHub and reads them as data. Nothing is saved or
run. The exit status is 1 when the labels that do not fit differ from pins.json, and 2
when the comparison could not finish.
"""
import argparse
import hashlib
import http.client
import json
import re
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from convert import problem, rows

MAX_FILE = 4 * 1024 * 1024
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


def read(case, commit, path, opener=urllib.request.urlopen):
    """Return one file of a pinned commit, or None if the commit does not have it."""
    url = f'https://raw.githubusercontent.com/{case.split("#")[0]}/{commit}/{quote(path)}'
    try:
        with opener(url, timeout=60) as reply:
            data = reply.read(MAX_FILE + 1)
            size = reply.headers.get("Content-Length")
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return None
        raise
    except http.client.HTTPException:
        raise ValueError(f"{case} {path} was cut off") from None
    if len(data) > MAX_FILE:
        raise ValueError(f"{case} {path} is larger than expected")
    if size is not None and len(data) != int(size):
        raise ValueError(f"{case} {path} was cut off")
    return data.decode("utf-8", "replace")


def misfits(text, heads, opener=urllib.request.urlopen):
    """Return {label id: reason} for the labels that do not fit their file."""
    labels = [(case, index, issue) for case, issues in rows(text)
              for index, issue in enumerate(issues, 1) if not problem(issue)]
    wanted = sorted({(case, issue["file_path"]) for case, _, issue in labels})
    with ThreadPoolExecutor(8) as pool:
        files = dict(pool.map(lambda key: (key, read(key[0], heads[key[0]], key[1], opener)), wanted))
    found = {f"{case}:{index}": misfit(files[case, issue["file_path"]], issue) for case, index, issue in labels}
    return {ident: reason for ident, reason in found.items() if reason}


def main(argv=None, opener=urllib.request.urlopen):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], allow_abbrev=False)
    parser.add_argument("dataset")
    args = parser.parse_args(argv)
    try:
        raw = Path(args.dataset).read_bytes()
        pins = json.loads((HERE / "pins.json").read_text(encoding="utf-8"))
        if hashlib.sha256(raw).hexdigest() != pins["sha256"]:
            raise ValueError("the dataset is not the file that pins.json describes")
        found = misfits(raw.decode("utf-8"), pins["heads"], opener)
    except (OSError, ValueError) as error:  # A failed download is an OSError.
        print(f"check: {error}", file=sys.stderr)
        return 2
    changed = sorted(k for k in found.keys() | pins["excluded"].keys() if found.get(k) != pins["excluded"].get(k))
    for ident in changed:
        print(f"{ident}: {found.get(ident, 'fits')}, but pins.json says {pins['excluded'].get(ident, 'it fits')}")
    print(f"{len(found)} labels do not fit, {len(changed)} differ from pins.json")
    return int(bool(changed))


if __name__ == "__main__":
    sys.exit(main())
