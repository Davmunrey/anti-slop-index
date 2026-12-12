# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Review a pull request as data. The separate publisher never runs a linter."""
import http.client
import io
import json
import os
import re
import sys
import time
from urllib.parse import quote

from . import verify
from .verify_stream import CHUNK_SIZE, review_stream

from .pr_batch import read_texts
from .pr_comment import MARKER, needs_review, render
from .pr_scan import scan

MAX_BYTES = 8 * 1024 * 1024


class _PrefixedResponse:
    """Replay the bytes used to decide whether an unknown-length response needs streaming."""

    def __init__(self, prefix, reply):
        self.prefix = io.BytesIO(prefix)
        self.reply = reply

    def read(self, size):
        return self.prefix.read(size) or self.reply.read(size)


def _review_raw(filename, reply):
    length = reply.getheader("Content-Length")
    if length is not None:
        if not re.fullmatch(r"[0-9]+", length):
            raise ValueError("Invalid response size.")
        size = int(length)
        if size > verify.LIMIT:
            return review_stream(filename, reply, size)
        data = reply.read(size + 1)
        if len(data) != size:
            raise ValueError("Incomplete response.")
        return verify.review_bytes(filename, data)

    # A short read need not be EOF. Keep at most one byte beyond the full-check limit.
    prefix = bytearray()
    while len(prefix) <= verify.LIMIT:
        chunk = reply.read(min(CHUNK_SIZE, verify.LIMIT + 1 - len(prefix)))
        if not chunk:
            return verify.review_bytes(filename, bytes(prefix))
        prefix.extend(chunk)
    return review_stream(filename, _PrefixedResponse(prefix, reply))


class ReadBudget:
    """Reserve REST calls for the final commit check and the separate publisher."""

    def __init__(self):
        self.exhausted = False

    def get(self, path):
        return request(path, budget=self)

    def raw(self, filename, sha):
        return read_raw(filename, sha, budget=self)


def _request(path, method, body, raw_file=None, budget=None):
    """Talk only to GitHub. Do not follow redirects or print response bodies."""
    if budget and budget.exhausted and not re.fullmatch(r"pulls/[0-9]+", path):
        raise OSError("GitHub read budget exhausted.")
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
        if budget:
            remaining = reply.getheader("X-RateLimit-Remaining")
            if reply.status == 429 or (remaining is not None and int(remaining) <= 8) or (
                    reply.status == 403 and reply.getheader("Retry-After") is not None):
                budget.exhausted = True
        if reply.status in (500, 502, 503, 504):
            raise ConnectionError("GitHub is temporarily unavailable.")
        if not 200 <= reply.status < 300:
            raise OSError(f"GitHub API returned HTTP {reply.status}. Check the workflow permissions.")
        if method == "GET" and (reply.status != 200 or reply.getheader("Content-Range") is not None):
            raise ValueError("Expected a complete GitHub response.")
        if raw_file is not None:
            return _review_raw(raw_file, reply)
        data = reply.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise OverflowError("GitHub API response exceeds 8 MiB.")
        try:
            return json.loads(data)
        except (ValueError, RecursionError):
            raise ValueError("Expected a GitHub JSON response.") from None
    finally:
        conn.close()


def request(path, method="GET", body=None, raw_file=None, budget=None):
    """Retry a transient read once. Never repeat a write after an ambiguous response."""
    try:
        return _request(path, method, body, raw_file, budget)
    except (TimeoutError, ConnectionError, http.client.HTTPException):
        if method != "GET":
            raise
        time.sleep(1)
        return _request(path, method, body, raw_file, budget)


def read_raw(filename, sha, budget=None):
    """A second route for large blobs and failed JSON reads. Never fetch LFS URLs."""
    if not re.fullmatch("[0-9a-f]{40}", sha):
        raise ValueError("Invalid blob identifier.")
    try:
        return request("git/blobs/" + sha, raw_file=filename, budget=budget)
    except (OSError, ValueError, http.client.HTTPException):
        return verify.unavailable(filename, "Both GitHub reads failed.",
                                  "Check permissions, API limits and file size. Retry or review the local file.")


def event_head():
    """Bind automatic checks to the triggering revision, even on queued reruns."""
    if os.environ.get("GITHUB_EVENT_NAME") == "pull_request":
        with open(os.environ["GITHUB_EVENT_PATH"], encoding="utf-8") as event:
            sha = json.load(event)["pull_request"]["head"]["sha"]
        if not isinstance(sha, str) or not re.fullmatch("[0-9a-f]{40}", sha):
            raise ValueError("Invalid event revision.")
        return sha
    return None


def write_summary(report):
    """List each returned path and its actual check in the Actions step summary."""
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if not path:
        return
    with open(path, "a", encoding="utf-8") as stream:
        print("### Anti-Slop file coverage", file=stream)
        print(f'\nCommit `{report["sha"]}` · {report["unscanned"]} paths unavailable.\n', file=stream)
        # Deduplicate remediation text so a large review fits in one Actions summary.
        guidance = {}
        for item in report["files"]:
            if item["status"] == "incomplete":
                guidance.setdefault((item["reason"], item["next_step"]), len(guidance) + 1)
        for (reason, action), key in guidance.items():
            print(f"{key}. {reason} {action}", file=stream)
        print(file=stream)
        print("| Path | Check | Result | Findings |\n| --- | --- | --- | --- |", file=stream)
        for item in report["files"]:
            name = quote(item["file"], safe="/ +", errors="replace")
            if len(name) > 180:
                name = name[:80] + "…" + name[-90:]
            tool = quote(item["tool"], safe=" -")
            status = item["status"]
            if status == "incomplete":
                status += f' ({guidance[item["reason"], item["next_step"]]})'
            print(f'| `{name}` | {tool} | {status} | {len(item["findings"])} |', file=stream)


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
        budget = ReadBudget()
        report = scan(budget.get, number, read_large=budget.raw, read_many=read_texts,
                      expected=event_head(), deadline=time.monotonic() + 40 * 60)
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
