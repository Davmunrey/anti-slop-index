# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Review a pull request as data. The separate publisher never runs a linter."""
import http.client
import json
import os
import re
import sys
import time
from urllib.parse import quote

from . import verify
from .verify_stream import review_stream

from .pr_comment import MARKER, render
from .pr_scan import scan

MAX_BYTES = 8 * 1024 * 1024


def _request(path, method, body, raw_file=None):
    """Talk only to GitHub. Do not follow redirects or print response bodies."""
    repo = os.environ["GITHUB_REPOSITORY"]
    if not re.fullmatch(r"[a-zA-Z0-9-]+/[a-zA-Z0-9_.-]+", repo):
        raise ValueError("Invalid repository.")
    headers = {"Authorization": "Bearer " + os.environ["GH_TOKEN"],
               "User-Agent": "anti-slop-review", "Accept": "application/vnd.github+json",
               "Content-Type": "application/json"}
    if raw_file is not None:
        headers["Accept"] = "application/vnd.github.raw+json"
    conn = http.client.HTTPSConnection("api.github.com", timeout=20)
    try:
        conn.request(method, f"/repos/{repo}/{path}",
                     None if body is None else json.dumps({"body": body}), headers)
        reply = conn.getresponse()
        if reply.status in (500, 502, 503, 504):
            raise ConnectionError("GitHub is temporarily unavailable.")
        if not 200 <= reply.status < 300:
            raise OSError(f"GitHub API returned HTTP {reply.status}. Check the workflow permissions.")
        if raw_file is not None:
            # Raw responses without a size are streamed with a hard byte limit.
            size = reply.getheader("Content-Length")
            if size is None or int(size) > verify.LIMIT:
                return review_stream(raw_file, reply, int(size) if size else None)
            data = reply.read(verify.LIMIT + 1)
            if len(data) != int(size):
                raise ValueError("Incomplete response.")
            return verify.review_bytes(raw_file, data)
        data = reply.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise OverflowError("GitHub API response exceeds 8 MiB.")
        try:
            return json.loads(data)
        except (ValueError, RecursionError):
            raise ValueError("Expected a GitHub JSON response.") from None
    finally:
        conn.close()


def request(path, method="GET", body=None, raw_file=None):
    """Retry a transient read once. Never repeat a write after an ambiguous response."""
    try:
        return _request(path, method, body, raw_file)
    except (TimeoutError, ConnectionError, http.client.HTTPException):
        if method != "GET":
            raise
        time.sleep(1)
        return _request(path, method, body, raw_file)


def read_raw(filename, sha):
    """A second route for large blobs and failed JSON reads. Never fetch LFS URLs."""
    if not re.fullmatch("[0-9a-f]{40}", sha):
        raise ValueError("Invalid blob identifier.")
    try:
        return request("git/blobs/" + sha, raw_file=filename)
    except (OSError, ValueError, http.client.HTTPException):
        return verify.unavailable(filename, "Both GitHub reads failed.",
                                  "Check permissions, API limits and file size. Retry or review the local file.")


def needs_review(report):
    return bool(report["unscanned"] or not report["files"] or any(
        item["status"] not in ("passed", "removed") or item["findings"] for item in report["files"]
    ))


def write_summary(report):
    """List each returned path and its actual check in the Actions step summary."""
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if not path:
        return
    with open(path, "a", encoding="utf-8") as stream:
        print("### Anti-Slop file coverage", file=stream)
        print(f'\nCommit `{report["sha"]}` · {report["unscanned"]} paths unavailable.\n', file=stream)
        print("| Path | Check | Result | Findings |\n| --- | --- | --- | --- |", file=stream)
        for item in report["files"]:
            name = quote(item["file"], safe="/ +", errors="replace")
            if len(name) > 180:
                name = name[:80] + "…" + name[-90:]
            tool = quote(item["tool"], safe=" -")
            print(f'| `{name}` | {tool} | {item["status"]} | {len(item["findings"])} |', file=stream)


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
        report = scan(request, number, read_large=read_raw)
        body = render(report, number, os.environ["GITHUB_REPOSITORY"])
        write_summary(report)
        # JSON keeps even unusual filenames on one line in the runner output file.
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as stream:
            output = {"sha": report["sha"], "body": body, "needs_review": needs_review(report)}
            print("review=" + json.dumps(output), file=stream)
    elif mode == "publish":
        data = json.loads(os.environ["REVIEW"])
        publish(number, data["sha"], data["body"])
        # The comment must survive a failed check so authors can see what to fix.
        if data.get("needs_review") is not False:
            raise SystemExit("Review required. Inspect the PR comment, fix the findings and rerun.")
    else:
        raise ValueError("Choose scan or publish.")


if __name__ == "__main__":
    main(sys.argv[1])
