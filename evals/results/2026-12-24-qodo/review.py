# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Run the free model review on the pull requests in pins.json and export what the bench scores.

    python3 -I review.py ready                    # every pull request is readable and still pinned
    python3 -I review.py review 1 OUT/1.json      # needs a local Ollama server and GH_TOKEN
    python3 -I review.py merge OUT/all.json OUT/*.json
    python3 -I review.py findings OUT/all.json OUT/every.json
    python3 -I review.py findings OUT/all.json OUT/open.json --open

The review is the product's own code, scorer/pr_model.py, with the settings of model-review.yml.
Pull requests are read through the GitHub API as data. Nothing here runs their code, and the
review never sees the labels.
"""
import argparse
import http.client
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
from scorer import advise, pr_model

MAX_REPLY = 32 * 1024 * 1024
SAMPLES = 3
TEMPERATURE = 0.7
MOST_SILENT = 10  # With more pull requests than this without an answer, the setup failed. That is not a score.
ATTEMPTS = 3  # For a GitHub read. A lost connection must not cost an hour of model time.


def cases():
    heads = json.loads((HERE / "pins.json").read_text(encoding="utf-8"))["heads"]
    rows = []
    for case, head in heads.items():
        match = re.fullmatch(r"([\w.-]+/[\w.-]+)#([1-9]\d*)", case)
        if not match or not re.fullmatch("[0-9a-f]{40}", head):
            raise ValueError("pins.json has an invalid pull request.")
        rows.append({"case": case, "head": head, "repo": match[1], "number": int(match[2])})
    return rows


def reader(repo, token, opener=urllib.request.urlopen, sleep=time.sleep):
    """Return a function that reads one repository through the GitHub API and retries a transient failure."""
    def get(path):
        call = urllib.request.Request(f"https://api.github.com/repos/{repo}/{path}", headers={
            "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28",
            **({"Authorization": f"Bearer {token}"} if token else {})})
        for attempt in range(1, ATTEMPTS + 1):
            try:
                with opener(call, timeout=60) as reply:
                    data = reply.read(MAX_REPLY + 1)
                break
            except (OSError, http.client.HTTPException) as error:
                lasting = isinstance(error, urllib.error.HTTPError) and error.code < 500 and error.code not in (403, 429)
                if lasting or attempt == ATTEMPTS:
                    raise
                sleep(10 * attempt)
        if len(data) > MAX_REPLY:
            raise ValueError("The GitHub reply is larger than expected.")
        return json.loads(data)
    return get


def pinned(row, reply):
    if reply["head"]["sha"] != row["head"]:
        raise ValueError(f'{row["case"]} moved from the pinned commit.')


def ready(open_reader):
    """Read every pull request before any model runs, so a bad token or a moved head costs nothing."""
    rows = cases()
    for row in rows:
        pinned(row, open_reader(row["repo"])(f'pulls/{row["number"]}'))
    return len(rows)


def review(row, get, model, request=None, **limits):
    """Review one pull request as the workflow does, and refuse a head other than the pinned one."""
    files = []

    def record(path):
        reply = get(path)
        if "/files" in path:
            files.extend(reply)
        else:
            pinned(row, reply)  # Before the model spends any time.
        return reply

    report = pr_model.scan(record, row["number"], "ollama", model, request=request, samples=SAMPLES,
                           prompt="recall", temperature=TEMPERATURE, **limits)
    # The comment opens at most SHOWN confident findings and folds the rest. Record which are open.
    shown = 0
    for finding in report["findings"]:
        finding["open"] = shown < pr_model.SHOWN and pr_model.confident(finding, report["samples"])
        shown += finding["open"]
        del finding["evidence"]  # The quoted code belongs to the project. The line and the commit locate it.
    # Record the changed lines the model was sent, so a miss can be told from a line it never read.
    # Hunks that the time budget left out are always the last ones.
    sent = {}
    for item in pr_model.items_from(files)[0][:report["items"] - report["late"]]:
        sent.setdefault(item["file"], set()).update(advise._new_side(item)[1])
    return dict(report, case=row["case"], sent={name: sorted(lines) for name, lines in sent.items()})


def merge(paths):
    """Join the reviews in the order of pins.json. Refuse a partial run, a mix of setups and a broken setup."""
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
    setups = {json.dumps([report["model"], {k: v for k, v in report["run"].items() if k != "GITHUB_RUN_ATTEMPT"}],
                         sort_keys=True) for report in found.values()}
    if not all(report["run"]["MODEL_DIGEST"] for report in found.values()):
        raise ValueError("A review has no model digest, so a moved model tag would go unnoticed.")
    if len(setups) != 1:
        raise ValueError(f"The reviews come from different setups: {'; '.join(sorted(setups))}")
    silent = [name for name in names if found[name]["error"]]
    if len(silent) > MOST_SILENT:
        raise ValueError(f"The setup failed: {len(silent)} pull requests have no usable answer.")
    return [found[name] for name in names]


def findings(reports, only_open=False):
    """Return the findings as slop-code bench reads them. Each one scores its first line only."""
    model = "/".join(sorted({report["model"] for report in reports}))
    return {"tool": f"{model}, {'open in the comment' if only_open else 'every finding'}", "findings": [
        {"case": report["case"], "file": f["file"], "line": f["line"], "kind": f["severity"], "message": f["claim"],
         "test": f["test"], "votes": f["votes"]}
        for report in reports for f in report["findings"] if f["open"] or not only_open]}


def summary(reports, defects):
    """Count what failed and how many labelled defects are near a changed line that was sent."""
    sent = {(report["case"], name): set(lines) for report in reports for name, lines in report["sent"].items()}

    def reached(slack):
        return sum(any(n + k in sent.get((d["case"], d["file"]), ()) for n in d["lines"]
                       for k in range(-slack, slack + 1)) for d in defects)
    return {"model": reports[0]["model"], "run": {k: v for k, v in reports[0]["run"].items() if k != "GITHUB_RUN_ATTEMPT"},
            "later_attempts": {r["case"]: r["run"]["GITHUB_RUN_ATTEMPT"] for r in reports
                               if r["run"]["GITHUB_RUN_ATTEMPT"] not in ("", "1")},
            "pull_requests": len(reports), "defects": len(defects), "defects_on_sent_lines": reached(0),
            "defects_within_three_lines": reached(3), "hunks_sent": sum(r["items"] - r["late"] for r in reports), "hunks_left_out": sum(r["omitted"] for r in reports),
            "hunks_without_an_answer": sum(r["unanswered"] for r in reports),
            "file_list_cut_at_100": [r["case"] for r in reports if r["truncated"]],
            "requests": sum(r["requests"] for r in reports), "requests_failed": sum(r["failed"] for r in reports),
            "without_an_answer": [r["case"] for r in reports if r["error"]]}


def main(argv=None, get=None, request=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], allow_abbrev=False)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("ready")
    one = commands.add_parser("review")
    one.add_argument("number", type=int, help="position in pins.json, from 1")
    one.add_argument("output")
    one.add_argument("--model", default="qwen3:14b")
    join = commands.add_parser("merge")
    join.add_argument("output")
    join.add_argument("inputs", nargs="+")
    export = commands.add_parser("findings")
    export.add_argument("input")
    export.add_argument("output")
    export.add_argument("--open", action="store_true", help="only the findings that the comment shows open")
    args = parser.parse_args(argv)
    token = os.environ.get("GH_TOKEN", "")
    if args.command == "ready":
        print(f"{ready(lambda repo: get or reader(repo, token))} pull requests are readable and pinned")
        return 0
    if args.command == "review":
        rows = cases()
        if not 1 <= args.number <= len(rows):
            parser.error(f"choose a position from 1 to {len(rows)}")
        row = rows[args.number - 1]
        # As in the product, the budget counts from the start of the job, before the model download.
        deadline = int(os.environ.get("MODEL_DEADLINE") or 0)
        budget = min(pr_model.BUDGET_SECONDS, max(0, deadline - time.time())) if deadline else pr_model.BUDGET_SECONDS
        result = review(row, get or reader(row["repo"], token), args.model, request, budget=budget)
        result["run"] = {name: os.environ.get(name, "") for name in
                         ("GITHUB_SHA", "GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT", "OLLAMA_VERSION", "MODEL_DIGEST")}
        print(f'{result["case"]}: {len(result["findings"])} findings, {result["items"] - result["late"]} hunks sent, '
              f'{result["omitted"]} left out, {result["failed"]} of {result["requests"]} requests failed')
    elif args.command == "merge":
        result = merge(args.inputs)
        truth = json.loads((HERE / "truth-bugs.json").read_text(encoding="utf-8"))
        print(json.dumps(summary(result, truth["defects"]), indent=1))
    else:
        result = findings(json.loads(Path(args.input).read_text(encoding="utf-8")), args.open)
    Path(args.output).write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
