# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Run the free model review on the 50 public pull requests in cases.json.

    python3 -I run.py review 1 OUT/1.json      # needs a local Ollama server and GH_TOKEN
    python3 -I run.py merge OUT/all.json OUT/*.json
    python3 -I run.py candidates OUT/all.json candidates.json

The review is the product's own code, scorer/pr_model.py, with the settings of model-review.yml.
Pull requests are read through the GitHub API as data. Nothing here runs or saves their code,
and nothing here reads the benchmark's expected comments.
"""
import argparse
import json
import os
import re
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
from scorer import pr_model

TOOL = "anti-slop"
MAX_REPLY = 32 * 1024 * 1024


def cases():
    rows = json.loads((HERE / "cases.json").read_text(encoding="utf-8"))["pull_requests"]
    for row in rows:
        match = re.fullmatch(r"([\w.-]+/[\w.-]+)#([1-9]\d*)", row["case"])
        if not match or not re.fullmatch("[0-9a-f]{40}", row["head"]):
            raise ValueError("cases.json has an invalid row.")
        row.update(repo=match[1], number=int(match[2]))
    return rows


def reader(repo, token, opener=urllib.request.urlopen):
    """Return a function that reads one repository through the GitHub API."""
    def get(path):
        call = urllib.request.Request(f"https://api.github.com/repos/{repo}/{path}", headers={
            "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28",
            **({"Authorization": f"Bearer {token}"} if token else {})})
        with opener(call, timeout=60) as reply:
            data = reply.read(MAX_REPLY + 1)
        if len(data) > MAX_REPLY:
            raise ValueError("The GitHub reply is larger than expected.")
        return json.loads(data)
    return get


def review(row, get, model, request=None):
    """Review one pull request as the workflow does, and refuse a head other than the frozen one."""
    if get(f'pulls/{row["number"]}')["head"]["sha"] != row["head"]:
        raise ValueError(f'{row["case"]} moved from the frozen commit.')
    report = pr_model.scan(get, row["number"], "ollama", model, request=request, samples=3, prompt="recall",
                           temperature=0.7)
    if report["sha"] != row["head"]:
        raise ValueError(f'{row["case"]} moved from the frozen commit.')
    # The comment opens at most SHOWN confident findings and folds the rest. Record which are open.
    shown = 0
    for finding in report["findings"]:
        finding["open"] = shown < pr_model.SHOWN and pr_model.confident(finding, report["samples"])
        shown += finding["open"]
    return dict(report, case=row["case"])


def merge(paths):
    """Join the reviews in the order of cases.json and refuse a missing or repeated one.

    A review whose model gave no usable answer stays, with its error and no findings: that is what a user gets.
    """
    found = {}
    for path in paths:
        report = json.loads(Path(path).read_text(encoding="utf-8"))
        if report["case"] in found:
            raise ValueError(f'{report["case"]} appears twice.')
        found[report["case"]] = report
    names = [row["case"] for row in cases()]
    missing = [name for name in names if name not in found]
    if missing or len(found) != len(names):
        raise ValueError(f"Incomplete run. Missing: {', '.join(missing) or 'unknown cases'}")
    return [found[name] for name in names]


def candidates(reports, only_open=False):
    """Return the findings in the shape that the benchmark's own judge reads."""
    return {name(report["case"]): {TOOL: [
        {"text": finding["claim"], "path": finding["file"], "line": finding["line"], "source": "inline"}
        for finding in report["findings"] if finding["open"] or not only_open]} for report in reports}


def name(case):
    repo, number = case.split("#")
    return f"https://github.com/{repo}/pull/{number}"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], allow_abbrev=False)
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("review")
    one.add_argument("number", type=int, help="position in cases.json, from 1")
    one.add_argument("output")
    one.add_argument("--model", default="qwen3:14b")
    join = commands.add_parser("merge")
    join.add_argument("output")
    join.add_argument("inputs", nargs="+")
    export = commands.add_parser("candidates")
    export.add_argument("input")
    export.add_argument("output")
    export.add_argument("--open", action="store_true", help="only the findings that the comment shows open")
    args = parser.parse_args(argv)
    if args.command == "review":
        rows = cases()
        if not 1 <= args.number <= len(rows):
            parser.error(f"choose a position from 1 to {len(rows)}")
        row = rows[args.number - 1]
        result = review(row, reader(row["repo"], os.environ.get("GH_TOKEN", "")), args.model)
        print(f'{result["case"]}: {len(result["findings"])} findings, {result["items"]} hunks sent, '
              f'{result["omitted"]} left out, {result["failed"]} of {result["requests"]} requests failed')
    elif args.command == "merge":
        result = merge(args.inputs)
    else:
        result = candidates(json.loads(Path(args.input).read_text(encoding="utf-8")), args.open)
    Path(args.output).write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
