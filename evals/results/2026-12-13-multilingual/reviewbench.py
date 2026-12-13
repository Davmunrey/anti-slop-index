# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Export a frozen head snapshot in ReviewBench's offline judging format."""
import argparse
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import re
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from scorer import verify  # noqa: E402

AGENT = "anti-slop"


def metadata(data):
    pr = json.loads(data)
    if not isinstance(pr, dict) or type(pr.get("pr_number")) is not int or pr["pr_number"] < 1:
        raise ValueError
    for key in ("base", "head"):
        if not isinstance(pr.get(key), str) or not re.fullmatch(r"[a-f0-9]{40}", pr[key]):
            raise ValueError
    if not isinstance(pr.get("repo"), str) or not re.fullmatch(
            r"https://github\.com/[A-Za-z0-9-]+/[A-Za-z0-9._-]+", pr["repo"]):
        raise ValueError
    return {key: pr[key] for key in ("repo", "pr_number", "base", "head")}


def snapshot_paths(root, data):
    """Use a trusted frozen checkout and reject symlinks in every relative component."""
    if not data.endswith(b"\0"):
        raise ValueError
    names = data[:-1].decode("utf-8").split("\0")
    if len(names) != len(set(names)):
        raise ValueError
    paths = {}
    for name in names:
        if "\\" in name or ":" in name or any(ord(char) < 32 for char in name):
            raise ValueError
        path = root
        for part in name.split("/"):
            if part in ("", ".", "..") or part.casefold() == ".git":
                raise ValueError
            path /= part
            if path.is_symlink():
                raise ValueError
        if not path.is_file():
            raise ValueError
        paths[str(path)] = name
    return paths


def export(root, pr, paths):
    start = time.monotonic()
    with redirect_stdout(io.StringIO()) as capture:
        status = verify.main(["--json", "--python-root", str(root), "--", *paths])
    review = json.loads(capture.getvalue())
    files = review["files"]
    basic = sum(f.get("level") == "text" for f in files)
    partial = sum(f.get("level") in {"partial", "binary"} for f in files)
    types = sum(any("literal returns" in check for check in f.get("checks", [])) for f in files)
    print(f"Files {len(files)}, basic text {basic}, partial or binary {partial}, "
          f"literal return checks {types}, incomplete {review['incomplete_count']}.", file=sys.stderr)
    if status not in (0, 1) or review["incomplete_count"] or [f["file"] for f in files] != list(paths):
        raise ValueError
    findings = []
    for file in review["files"]:
        for item in file["findings"]:
            findings.append({
                "producer": AGENT,
                "file": paths[file["file"]],
                "start_line": item["line"],
                "end_line": item["line"],
                "message": f"{item['rule']} at column {item['column']}. {item['problem']} {item['fix']}",
            })
    return dict(pr=pr, agent=AGENT, findings=findings,
                usage={"time_in_ms": round((time.monotonic() - start) * 1000)})


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True, help="Frozen checkout at head")
    parser.add_argument("--pr", type=Path, required=True, help="ReviewBench pr.json")
    parser.add_argument("--paths", type=Path, required=True, help="NUL-terminated changed filenames at head")
    args = parser.parse_args(argv)
    try:
        root = args.repo.resolve(strict=True)
        pr = metadata(args.pr.read_bytes())
        paths = snapshot_paths(root, args.paths.read_bytes())
        result = export(root, pr, paths)
    except (OSError, ValueError, RuntimeError):
        parser.error("Check the snapshot, PR metadata, path list and tool availability. Review incomplete.")
    print(json.dumps(result))


if __name__ == "__main__":
    main()
