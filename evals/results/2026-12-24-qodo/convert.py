# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Convert Qodo's PR-Review-Bench (MIT) to the truth format of slop-code bench.

Input: git_code_review_bench_100_w_open_prs.jsonl from
https://huggingface.co/datasets/Qodo/PR-Review-Bench

The output holds only the pull request, file and line range of each issue. Titles,
descriptions and code snippets stay out, because the snippets quote projects with
their own licenses. pins.json, written by check.py, names the commit each pull request
pointed at and the labels that do not fit it.
"""
import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path, PurePosixPath

HERE = Path(__file__).resolve().parent
MAX_BYTES = 16 * 1024 * 1024
MAX_SPAN = 1000  # The most lines slop-code bench accepts for one defect.
_PR = re.compile(r"https://github\.com/([\w.-]+/[\w.-]+)/pull/([1-9]\d*)/?")


def case_name(row, number):
    match = _PR.fullmatch(row.get("pr_url_to_review") or "") if isinstance(row, dict) else None
    if not match or not isinstance(row.get("issues"), list):
        raise ValueError(f"line {number}: expected pr_url_to_review and a list of issues")
    if row.get("num_of_issues") not in (None, len(row["issues"])):
        raise ValueError(f"line {number}: num_of_issues does not match the issues")
    return f"{match[1]}#{match[2]}"


def problem(issue):
    """Return why an issue cannot be placed on a line, or None."""
    if not isinstance(issue, dict):
        return "malformed"
    name, start, end = (issue.get(k) for k in ("file_path", "start_line", "end_line"))
    if not isinstance(name, str) or not name.strip() or not name.isprintable():
        return "no file"
    path = PurePosixPath(name)
    if path.is_absolute() or ".." in path.parts:
        return "unsafe path"
    if type(start) is not int or type(end) is not int or not 1 <= start <= end:
        return "no line range"
    return "range too long" if end - start >= MAX_SPAN else None


def rows(text):
    """Yield (case, issues) and refuse a dataset with an unknown shape."""
    seen = set()
    for number, line in enumerate(text.split("\n"), 1):
        if not line.strip():
            continue
        row = json.loads(line)
        case = case_name(row, number)
        if case in seen:
            raise ValueError(f"line {number}: {case} appears twice")
        seen.add(case)
        yield case, row["issues"]


def convert(text, kind="all", excluded=None):
    """Return (defects, counts). A label without a usable location is counted, never guessed."""
    defects, skipped, cases = [], Counter(), 0
    for case, issues in rows(text):
        cases += 1
        for index, issue in enumerate(issues, 1):
            ident = f"{case}:{index}"
            reason = problem(issue) or (excluded or {}).get(ident)
            if reason:
                skipped[reason] += 1
            elif kind != "all" and bool(issue.get("rule_name")) != (kind == "rules"):
                skipped["other kind"] += 1
            else:
                defects.append({"id": ident, "case": case, "file": issue["file_path"],
                                "lines": list(range(issue["start_line"], issue["end_line"] + 1))})
    return defects, {"pull_requests": cases, "defects": len(defects), "skipped": dict(sorted(skipped.items()))}


def render(defects, source):
    body = ",\n".join("  " + json.dumps(d) for d in defects)
    return f'{{\n "source": {json.dumps(source)},\n "defects": [\n{body}\n ]\n}}\n'


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], allow_abbrev=False)
    parser.add_argument("dataset")
    parser.add_argument("output")
    parser.add_argument("--kind", choices=("all", "bugs", "rules"), default="all",
                        help="bugs: issues with no rule_name. rules: issues that break a named project rule.")
    args = parser.parse_args(argv)
    try:
        path = Path(args.dataset)
        if path.stat().st_size > MAX_BYTES:
            raise ValueError("the dataset is larger than expected")
        raw = path.read_bytes()
        pins = json.loads((HERE / "pins.json").read_text(encoding="utf-8"))
        digest = hashlib.sha256(raw).hexdigest()
        if digest != pins["sha256"]:
            raise ValueError("the dataset is not the file that pins.json describes; run check.py first")
        defects, counts = convert(raw.decode("utf-8"), args.kind, pins["excluded"])
        source = {"dataset": "Qodo/PR-Review-Bench", "license": "MIT", "kind": args.kind, "sha256": digest}
        Path(args.output).write_text(render(defects, source), encoding="utf-8")
    except (OSError, ValueError, KeyError) as error:
        print(f"convert: {error}", file=sys.stderr)
        return 2
    print(json.dumps(counts, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
