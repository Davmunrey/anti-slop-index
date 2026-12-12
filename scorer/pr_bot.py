# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Review a pull request as data. The separate publisher never runs a linter."""
import http.client
import json
import os
import re
import sys

from .pr_comment import MARKER, render
from .pr_scan import scan

MAX_BYTES = 8 * 1024 * 1024


def request(path, method="GET", body=None):
    """Talk only to GitHub. Do not follow redirects or print response bodies."""
    repo = os.environ["GITHUB_REPOSITORY"]
    if not re.fullmatch(r"[a-zA-Z0-9-]+/[a-zA-Z0-9_.-]+", repo):
        raise ValueError("Invalid repository.")
    headers = {"Authorization": "Bearer " + os.environ["GH_TOKEN"],
               "User-Agent": "anti-slop-review", "Accept": "application/vnd.github+json",
               "Content-Type": "application/json"}
    conn = http.client.HTTPSConnection("api.github.com", timeout=20)
    try:
        conn.request(method, f"/repos/{repo}/{path}",
                     None if body is None else json.dumps({"body": body}), headers)
        reply = conn.getresponse()
        if not 200 <= reply.status < 300:
            raise OSError(f"GitHub API returned HTTP {reply.status}. Check the workflow permissions.")
        data = reply.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise OverflowError("GitHub API response exceeds 8 MiB.")
        try:
            return json.loads(data)
        except (ValueError, RecursionError):
            raise ValueError("Expected a GitHub JSON response.") from None
    finally:
        conn.close()


def publish(number, expected, body):
    if not re.fullmatch("[0-9a-f]{40}", expected) or not body.startswith(MARKER):
        raise ValueError("Missing or invalid review output.")
    path = f"issues/{number}/comments"
    for page in range(1, 11):
        comments = request(f"{path}?per_page=100&page={page}")
        existing = next((item for item in comments
                         if item["user"]["login"] == "github-actions[bot]"
                         and (item["body"] or "").startswith(MARKER)), None)
        if existing or len(comments) < 100:
            break
    else:
        raise ValueError("Too many comments to rule out a duplicate.")
    pr = request(f"pulls/{number}")
    if pr["state"] != "open" or pr["head"]["sha"] != expected:
        raise ValueError("The pull request changed. Skipping the stale review.")
    if existing:
        request(f'issues/comments/{int(existing["id"])}', "PATCH", body)
    else:
        request(path, "POST", body)


def main(mode):
    number = int(os.environ["PR_NUMBER"])
    if number < 1:
        raise ValueError("Invalid pull request number.")
    if mode == "scan":
        report = scan(request, number)
        body = render(report, number, os.environ["GITHUB_REPOSITORY"])
        # JSON keeps even unusual filenames on one line in the runner output file.
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as stream:
            print("review=" + json.dumps({"sha": report["sha"], "body": body}), file=stream)
    elif mode == "publish":
        data = json.loads(os.environ["REVIEW"])
        publish(number, data["sha"], data["body"])
    else:
        raise ValueError("Choose scan or publish.")


if __name__ == "__main__":
    main(sys.argv[1])
