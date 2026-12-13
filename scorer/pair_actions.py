# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Review two GitHub PR numbers against a shared ancestor without a working tree."""
import base64
import os
import re
import sys
import tempfile
from pathlib import Path

from . import compare_pair, pair_summary, pr_bot, pr_tree, slop_score


def _snapshot(numbers):
    pulls = []
    for number in numbers:
        pr = pr_bot.request(f"pulls/{number}")
        head, base = pr["head"]["sha"], pr["base"]["sha"]
        target = pr["base"]["ref"]
        if (pr["number"] != number or pr["state"] != "open" or not pr_tree._oid(head)
                or not pr_tree._oid(base) or not isinstance(target, str) or not target):
            raise ValueError
        pulls.append((head, base, target))
    if pulls[0][1:] != pulls[1][1:]:
        raise ValueError
    return tuple(pulls)


def _ancestor(a, b):
    if a == b:
        return a
    data = pr_bot.request(f"compare/{a}...{b}?per_page=1")
    oid = data["merge_base_commit"]["sha"]
    if not pr_tree._oid(oid):
        raise ValueError
    return oid


def _fetch(path, repo, revisions, key):
    # The token is confined to this fetch, never passed in process arguments,
    # persisted in Git config, or exposed to the comparator or linters.
    slop_score._git(["init", "-q", "--bare", "--template="], path)
    auth = base64.b64encode(("x-access-token:" + key).encode()).decode()
    os.environ["ANTI_SLOP_GIT_HEADER"] = "Authorization: Basic " + auth
    try:
        slop_score._git(["-c", "http.followRedirects=false", "-c", "credential.helper=",
                         "--config-env=http.https://github.com/.extraHeader=ANTI_SLOP_GIT_HEADER",
                         "fetch", "--no-tags", "--no-write-fetch-head", "--no-recurse-submodules",
                         "--depth=1", f"https://github.com/{repo}.git", *dict.fromkeys(revisions)], path)
    finally:
        del os.environ["ANTI_SLOP_GIT_HEADER"]


def _run():
    repo = os.environ["GITHUB_REPOSITORY"]
    numbers = [os.environ["LEFT_PR"], os.environ["RIGHT_PR"]]
    if (not re.fullmatch(r"[a-zA-Z0-9-]+/[a-zA-Z0-9_.-]+", repo) or repo.split("/")[1] in (".", "..")
            or numbers[0] == numbers[1] or not all(re.fullmatch(r"[1-9][0-9]{0,9}", n) for n in numbers)):
        raise ValueError
    left, right = map(int, numbers)
    snapshot = _snapshot((left, right))
    # A branch may have moved on since one or both PRs began. Use the common
    # ancestor of both fork points so the comparison uses the same expectations.
    forks = [_ancestor(base, head) for head, base, _ in snapshot]
    base = _ancestor(*forks)
    revisions = (base, snapshot[0][0], snapshot[1][0])
    cwd = Path.cwd()
    key = os.environ.pop("GH_TOKEN")
    try:
        with tempfile.TemporaryDirectory() as folder:
            _fetch(Path(folder), repo, revisions, key)
            os.chdir(folder)
            try:
                report = compare_pair.compare(*revisions)
            finally:
                os.chdir(cwd)
    finally:
        os.environ["GH_TOKEN"] = key
    if _snapshot((left, right)) != snapshot:
        raise ValueError
    summary = pair_summary.render(report, repo, left, right)
    if forks[0] != forks[1]:
        summary += ("\n\n**Different starting points.** Both reviews use the older shared ancestor. "
                    "Changes from the target branch can appear in the results.\n")
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as stream:
        stream.write(summary)
    return {"incomplete": 2, "findings": 1}.get(report["status"], 0)


def main():
    try:
        return _run()
    except pr_tree._READ_ERRORS + (KeyError, TypeError, slop_score.GitError):
        print("Comparison unavailable. Use two distinct open PRs targeting the same branch. "
              "Check for changed revisions, missing objects, permissions or API limits.", file=sys.stderr)
        return 2
