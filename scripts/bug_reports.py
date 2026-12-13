# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Write a bounded digest of recent public issue reports without copying issue text."""
import argparse
import http.client
import json
import re
import sys
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlencode

PROJECT = "Davmunrey/anti-slop-index"
CHECKS = {
    PROJECT: "Compare the expected result with a small synthetic example and add a regression test.",
    "astral-sh/ruff": "Check the pinned Ruff release and the Python rules enabled in verify_python.",
    "oxc-project/oxc": "Check whether the affected Oxlint rule or file type runs in verify_js.",
    "ast-grep/ast-grep": "Check the pinned parser on a small example in the affected language.",
    "microsoft/playwright": "Check the affected browser against the site and editor interaction tests.",
}
SIGNALS = (
    ("Crash", r"\b(?:crash(?:es)?|panic(?:s)?)\b"),
    ("Regression", r"\bregression\b"),
    ("Missed diagnostic", r"\bfalse negatives?\b"),
    ("False alarm", r"\bfalse positives?\b"),
    ("Reported bug", r"\bbug\b"),
)
PAGE = 50
PER_SOURCE = 5
MAX_BYTES = 4 * 1024 * 1024
STAMP = "%Y-%m-%dT%H:%M:%SZ"


def _fetch(repo, since):
    # No credentials, proxy environment, remote pagination links or redirects.
    params = urlencode({"q": f"repo:{repo} is:public is:issue is:open updated:>={since}",
                        "sort": "updated", "order": "desc", "per_page": PAGE})
    with closing(http.client.HTTPSConnection("api.github.com", timeout=10)) as conn:
        conn.request("GET", "/search/issues?" + params,
                     headers={"Accept": "application/vnd.github+json", "User-Agent": "anti-slop-index"})
        response = conn.getresponse()
        if response.status != 200:
            raise ValueError
        raw = response.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError
        return json.loads(raw.decode("utf-8"))


def _issue(repo, item, since, until):
    if not isinstance(item, dict) or item.get("private", False) is not False:
        raise ValueError
    if "pull_request" in item or item["state"] != "open":
        return None
    number = item["number"]
    if type(number) is not int or not 1 <= number <= 2**31 - 1:
        raise ValueError
    url = f"https://github.com/{repo}/issues/{number}"
    if (item["html_url"] != url or item["url"] != f"https://api.github.com/repos/{repo}/issues/{number}"
            or item["repository_url"] != f"https://api.github.com/repos/{repo}"):
        raise ValueError
    updated = item["updated_at"]
    if datetime.strptime(updated, STAMP).strftime(STAMP) != updated:
        raise ValueError
    if not since <= updated <= until:
        return None
    # Only the category survives. Never copy user-supplied Markdown into a report.
    if not isinstance(item["labels"], list) or not isinstance(item["title"], str):
        raise TypeError
    labels = [label["name"] for label in item["labels"]]
    text = " | ".join([item["title"][:256], *labels]).lower().replace("-", " ").replace("_", " ")
    for rank, (_, pattern) in enumerate(SIGNALS):
        if re.search(pattern, text):
            return rank, updated, number
    return None


def _source(repo, since, until):
    page = _fetch(repo, since)
    items, total, partial = page["items"], page["total_count"], page["incomplete_results"]
    if (not isinstance(items, list) or len(items) > PAGE or type(total) is not int
            or total < len(items) or type(partial) is not bool):
        raise ValueError
    partial |= len(items) < min(total, PAGE)
    matches = {}
    for item in items:
        try:
            candidate = _issue(repo, item, since, until)
            if candidate:
                matches.setdefault(candidate[2], candidate)
        except (KeyError, TypeError, ValueError):
            partial = True
    status = "incomplete" if partial else "sampled" if total > PAGE else "complete"
    summary = {"repo": repo, "status": status, "examined": len(items), "matched": len(matches)}
    return summary, list(matches.values())


def collect(now):
    since = (now - timedelta(days=7)).strftime(STAMP)
    until = now.strftime(STAMP)
    sources, queue = [], []
    for repo in CHECKS:
        try:
            summary, items = _source(repo, since, until)
        except (OSError, http.client.HTTPException, ValueError, TypeError, KeyError, RecursionError):
            summary, items = {"repo": repo, "status": "unavailable", "examined": 0, "matched": 0}, []
        sources.append(summary)
        for rank, updated, number in items:
            queue.append((repo != PROJECT, rank, updated, repo, number))
    # Stable sorts put our reports first, then signal order, newest update and issue identity.
    queue.sort(key=lambda row: row[3:])
    queue.sort(key=lambda row: row[2], reverse=True)
    queue.sort(key=lambda row: row[:2])
    reports = []
    kept = dict.fromkeys(CHECKS, 0)
    for _, rank, _, repo, number in queue:
        if kept[repo] < PER_SOURCE:
            kept[repo] += 1
            reports.append({"repo": repo, "number": number, "signal": SIGNALS[rank][0],
                            "url": f"https://github.com/{repo}/issues/{number}", "check": CHECKS[repo]})
    incomplete = any(row["status"] in ("incomplete", "unavailable") for row in sources)
    return {"since": since, "until": until, "incomplete": incomplete, "sources": sources, "reports": reports}


def markdown(data):
    rows = ["# Public bug reports", "", f'Open issues updated from {data["since"]} to {data["until"]}.',
            f"Review up to {PER_SOURCE} leads per project from its {PAGE} most recently updated issues.",
            "Check each report against the version in use before changing code.", ""]
    if data["incomplete"]:
        rows.extend(["**Incomplete search.** See the source table and retry missing checks.", ""])
    if not data["reports"]:
        rows.append("No matching reports in the issues examined.")
    for rank, issue in enumerate(data["reports"], 1):
        rows.append(f'{rank}. [{issue["repo"]}#{issue["number"]}]({issue["url"]}) · '
                    f'{issue["signal"]}. {issue["check"]}')
    rows.extend(["", "| Source | Search | Examined | Matched |", "| --- | --- | ---: | ---: |"])
    for source in data["sources"]:
        rows.append(f'| {source["repo"]} | {source["status"]} | {source["examined"]} | {source["matched"]} |')
    return "\n".join(rows) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Directory for bug-reports.json and bug-reports.md.")
    output = parser.parse_args(argv).output
    data = collect(datetime.now(timezone.utc))
    text = markdown(data)
    try:
        output.mkdir(parents=True, exist_ok=True)
        (output / "bug-reports.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        (output / "bug-reports.md").write_text(text, encoding="utf-8")
    except OSError:
        print("Cannot write the digest. Check the output directory.", file=sys.stderr)
        return 2
    print(text, end="")
    return int(data["incomplete"])


if __name__ == "__main__":
    sys.exit(main())
