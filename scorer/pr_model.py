# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Ask a model on this runner for defects in a pull request, and keep only findings that quote the change.

The scan step reads the pull request through the GitHub API as data and sends its patches to a
model server on the loopback interface. No secret and no paid service is involved. The separate
publish step writes one comment and never runs a model.
"""
import json
import os
import re
import sys
import time
from urllib.parse import quote

from . import advise, ai_inputs, ai_providers, ai_transport, pr_bot

MARKER = "<!-- anti-slop-model:v1 -->"
STALE = "The pull request changed. Skipping the stale review."  # The message of pr_bot.publish.
MAX_ITEMS = 16
MAX_BYTES = 32 * 1024
MAX_FILES = 100
MAX_NAME = 300
MAX_BODY = 60000  # GitHub refuses comments over 65,536 characters.
# A free runner read about 25 prompt tokens a second with qwen3:14b. One request of 32 KiB passed the
# 15-minute limit of that run, while the measured pull requests averaged about 3 KiB. Larger changes go in batches.
BATCH_BYTES = 12 * 1024
REASON_TOKENS = 12288  # The limit in the GPU trial. There 5 to 17% of the requests got no answer, most because they ran past it.
BUDGET_SECONDS = 70 * 60  # Start no request after this, so the 90-minute job can still finish.
_LOCAL = {"ollama", "llamacpp", "vllm", "lmstudio", "sglang"}
_STUDY = "https://github.com/Davmunrey/anti-slop-index/tree/main/evals/results/2026-12-13-free-model"


def items_from(files):
    """Turn API file entries into reviewable hunks, within the limits a small model can read."""
    items, omitted, size = [], 0, 0
    for entry in files:
        name, patch = entry.get("filename"), entry.get("patch")
        if (entry.get("status") == "removed" or not isinstance(name, str) or not isinstance(patch, str)
                or not name.isprintable() or len(name) > MAX_NAME or ai_inputs.sensitive(name)
                or ai_inputs.sensitive(patch)):
            omitted += 1  # Removed, binary, oversized, or possibly holding a credential.
            continue
        for hunk in re.split(r"(?m)(?=^@@ -)", patch):
            if not hunk.startswith("@@ -"):
                continue
            if len(items) >= MAX_ITEMS or size + len(hunk.encode()) > MAX_BYTES:
                omitted += 1
                continue
            items.append({"id": len(items) + 1, "file": name, "patch": hunk})
            size += len(hunk.encode())
    return items, omitted


def batches(items, limit=BATCH_BYTES):
    """Split hunks into requests that a free runner answers in time. A small change stays one request."""
    groups, size = [], 0
    for item in items:
        length = len(item["patch"].encode())
        if not groups or size + length > limit:
            groups.append([])
            size = 0
        groups[-1].append(dict(item, id=len(groups[-1]) + 1))
        size += length
    return groups


def scan(get, number, provider, model, request=None, samples=1, prompt="precise", temperature=None,
         budget=BUDGET_SECONDS, clock=time.monotonic, reason=False):
    """Ask the model `samples` times for each batch and keep each grounded line once.

    `reason` lets a local model think before it answers. That takes thousands of tokens, so it needs a GPU.
    """
    pr = get(f"pulls/{number}")
    sha = pr["head"]["sha"]
    if not isinstance(sha, str) or not re.fullmatch("[0-9a-f]{40}", sha):
        raise ValueError("Invalid head revision.")
    if not 1 <= samples <= 5 or prompt not in ("precise", "recall"):
        raise ValueError("Use 1 to 5 samples and the precise or recall prompt.")
    files = get(f"pulls/{number}/files?per_page={MAX_FILES}")
    if not isinstance(files, list):
        raise ValueError("Invalid pull request file list.")
    if get(f"pulls/{number}")["head"]["sha"] != sha:
        raise ValueError("The pull request changed while it was read. Run the review again.")
    items, omitted = items_from(files)
    report = {"sha": sha, "model": model, "items": len(items), "omitted": omitted,
              "truncated": pr.get("changed_files", 0) > len(files), "findings": [], "rejected": 0, "outside": 0,
              "samples": samples, "requests": 0, "failed": 0, "late": 0, "unanswered": 0, "error": None}
    if not items:
        return report
    route = ai_providers.resolve(provider, model)
    text = advise._FINDINGS_RECALL if prompt == "recall" else advise._FINDINGS
    system = text + " Write the values in English. Keep the JSON field names unchanged."
    send = request or ai_transport.request  # Look it up at call time, so tests can replace it.
    kept, seen, outside, rejected, errors, votes = [], set(), set(), 0, [], {}
    # A request that fails after nearly the whole time limit timed out. The next sample of the same batch would too.
    slow = 0.9 * (ai_transport.LOCAL_TIMEOUT if provider in _LOCAL else ai_transport.TIMEOUT)
    start = clock()
    for group in batches(items):
        data = ai_providers.payload(route, model, system, advise._json({"items": group}),
                                    REASON_TOKENS if reason else 4096)
        if provider in _LOCAL:
            # Small local models follow a JSON schema more reliably, and answer faster without a long chain of thought.
            data["response_format"] = {"type": "json_object"}
            if not reason:
                data["reasoning_effort"] = "none"
        if temperature is not None:
            data["temperature"] = temperature
        sent = answered = 0
        for _ in range(samples):
            if clock() - start >= budget:
                break
            report["requests"] += 1
            sent += 1
            began = clock()
            try:
                answer = send(route.url, advise._json(data).encode(), "", route.protocol)
                # Repairing a badly copied quote belongs to the measured GPU setup. With qwen3:14b on 106 frozen
                # commits it found 17 bugs and not 14, and lowered precision from 4.3% to 3.7% with 131 more findings.
                found, dropped = advise._findings(answer, group, "", salvage=reason)
            except ValueError as error:
                errors.append(str(error))
                if clock() - began >= slow:
                    break
                continue
            answered += 1
            rejected += len(dropped)
            for key in {(f["file"], f["line"]) for f in found if f.get("changed")}:
                votes[key] = votes.get(key, 0) + 1
            for finding in found:
                key = (finding["file"], finding["line"])
                # Comment only where the pull request changes code. Filter each sample before joining them,
                # so a quote of context lines in one sample cannot hide a quote of changed lines in another.
                # On 59 historical fixes with qwen3:14b this dropped 26 of 113 findings, lost one borderline
                # match and raised precision from 35% to 44%.
                if not finding.get("changed"):
                    outside.add(key)
                elif key not in seen:
                    seen.add(key)
                    kept.append(finding)
        if not sent:
            report["late"] += len(group)  # Not sent: the job would run out of time.
        elif not answered:
            report["unanswered"] += len(group)  # Sent, but no sample gave a usable answer.
    report.update(failed=len(errors), omitted=omitted + report["late"])
    if len(errors) == report["requests"]:
        report["error"] = errors[0] if errors else "The review ran out of time before the model answered."
        return report
    # List the lines that several samples agree on first. On 59 historical fixes with qwen3:14b, 67% of the lines
    # from two or more of three samples sat at a known defect, against 39% of the lines from one sample.
    kept = [dict(f, votes=votes[(f["file"], f["line"])]) for f in kept]
    kept.sort(key=lambda f: -f["votes"])
    report.update(findings=kept, rejected=rejected, outside=len(outside - seen))
    return report


def _plain(text):
    # Model text is untrusted. Stop markup, entities, mentions, issue references and autolinks acting on GitHub.
    text = " ".join(text.split()).replace("&", "&amp;")
    text = re.sub(r"[`*_<>\[\]|\\]", lambda m: "\\" + m.group(0), text)
    text = text.replace("@", "@\u200b").replace("#", "#\u200b")
    # No word boundary: GitHub also links "_www." and "1https://".
    text = re.sub(r"(?i)(www)\.", "\\1\u200b.", text).replace("://", ":\u200b//")
    return re.sub(r"(?i)\b(gh)-(?=\d)", "\\1\u200b-", text)


def _code(text):
    text = " ".join(text.split())
    fence = "`" * (max((len(run) for run in re.findall(r"`+", text)), default=0) + 1)
    return f"{fence} {text} {fence}"


SHOWN = 5  # At most this many findings stay open in the comment.
_GENERIC = re.compile(r"\s*(?:verify|check|ensure|confirm|make sure)\b", re.IGNORECASE)
_TESTS = re.compile(r"(?:^|/)(?:tests?|__tests__|spec|androidTest)/|(?:^|/)(?:test_[^/]+|tests|conftest)\.py$"
                    r"|(?:^|/)tests\.rs$|[._-](?:test|spec)\.[A-Za-z0-9]+$", re.IGNORECASE)


def confident(finding, samples):
    """Return whether a finding earns a place open in the comment.

    On the 59 development fixes with qwen3:14b, a line that one of three samples reported named a known bug
    6 times in 41. None of the 10 findings across three models whose check was generic, such as "Verify that
    ...", named one. Findings in test files were all wrong on our own pull requests; the benchmark has none.
    Keeping the rest cut the open findings from 105 to 63 and raised precision from 41% to 60%. Five of the
    43 bugs found move into the fold, where they stay one click away.
    """
    return ((samples < 2 or finding.get("votes", 1) >= 2)
            and not _GENERIC.match(finding.get("test", ""))
            and not _TESTS.search(finding.get("file", "")))


def render(report, repo, limit=MAX_BODY):
    lines = [MARKER, "### Anti-Slop model review (experimental)", ""]
    samples, requests, failed = report.get("samples", 1), report.get("requests", 0), report.get("failed", 0)
    asked = f' · {samples} samples' if samples > 1 else ""
    if failed:
        asked += f' · {requests - failed} of {requests} requests answered'
    lines.append(f'`{report["sha"][:12]}` · model {_code(report["model"])} on this runner' + asked + ' · '
                 f'{len(report["findings"])} findings · {report["rejected"]} findings dropped as ungrounded or over the limit'
                 + (f' · {report["outside"]} on unchanged lines not shown' if report.get("outside") else ""))
    if report["error"]:
        lines += ["", "The model gave no usable answer. Nothing was posted as a finding. Rerun the job to try again."]
    elif not report["items"]:
        lines += ["", "No reviewable change. Removed, binary and very large files are skipped."]
    elif not report["findings"]:
        lines += ["", "No grounded findings in the reviewed hunks."]
    # Findings arrive with the most votes first. Show open only those that pass confident(), at most SHOWN,
    # and fold the rest, so every finding stays one click away.
    picked = [n for n, finding in enumerate(report["findings"]) if confident(finding, samples)][:SHOWN]
    shown = [report["findings"][n] for n in picked]
    folded = [finding for n, finding in enumerate(report["findings"]) if n not in picked]
    bar = ("reported by two or more samples, with a concrete check, outside test files" if samples > 1
           else "with a concrete check, outside test files")
    if shown and folded:
        lines += ["", f"Open below: findings {bar}, at most {SHOWN}. The rest are folded."]
    elif folded:
        lines += ["", f"No finding was {bar}. The less certain ones are folded below."]
    lines += _finding_rows(shown, 1, report, repo)
    if folded:
        noun = "finding" if len(folded) == 1 else "findings"
        lines += ["", "<details>", f"<summary>{len(folded)} less certain {noun}</summary>"]
        lines += _finding_rows(folded, len(shown) + 1, report, repo) + ["", "</details>"]
    if report.get("unanswered"):
        lines += ["", f'{report["unanswered"]} hunks got no usable answer from the model. Review them by hand.']
    if report["omitted"] or report["truncated"]:
        lines += ["", f'{report["omitted"]} hunks or files were not sent to the model. '
                      + (f'{report["late"]} of them waited past the time limit of this job. '
                         if report.get("late") else "")
                      + ("The pull request has more files than were read. " if report["truncated"] else "")
                      + "Review them by hand."]
    lines += ["", ("Each finding quotes code found at the linked line. A quote shows the code exists, not that the "
                   f"defect is real. Reproduce it with the check before you act. [How well this model scores]({_STUDY})."),
              "", "— `github-actions[bot]`"]
    body = "\n".join(lines)
    if limit is not None and len(body) > limit:
        cut = body[:limit].rsplit("\n", 1)[0]
        # Count whole lines: a tag that the model quotes sits inside a row and never fills a line.
        rows = cut.split("\n")
        if rows.count("<details>") > rows.count("</details>"):
            cut += "\n\n</details>"  # Never leave a folded section open.
        body = cut + "\n\nThe comment was shortened to fit GitHub's limit. See the Actions summary for the rest."
    return body


def _finding_rows(findings, start, report, repo):
    rows = []
    for n, finding in enumerate(findings, start):
        link = f'https://github.com/{repo}/blob/{report["sha"]}/{quote(finding["file"])}#L{finding["line"]}'
        votes = finding.get("votes", 1)
        agree = f' · {votes} of {report.get("samples", 1)} samples' if votes > 1 else ""
        rows += ["", (f'{n}. [{_code(finding["file"] + ":" + str(finding["line"]))}]({link}) · '
                      f'{finding["severity"]}{agree} · {_plain(finding["claim"])}'),
                 f'   Quote {_code(finding["evidence"])}',
                 f'   Check · {_plain(finding["test"])}']
    return rows


def _temperature(text):
    """Read a sampling temperature; "none" leaves it to the model's own default."""
    if text.lower() == "none":
        return None
    value = float(text)
    if not 0 <= value <= 2:
        raise ValueError("out of range")
    return value


def _setting(name, default, kind=str):
    """Read an optional setting. Unset or blank uses the default; a bad value names the variable."""
    text = os.environ.get(name, "").strip() or default
    try:
        return kind(text)
    except ValueError:
        raise ValueError(f"{name} has an invalid value: {text[:40]!r}.") from None


def main(mode):
    number = int(os.environ["PR_NUMBER"])
    if number < 1:
        raise ValueError("Invalid pull request number.")
    if mode == "scan":
        # Defaults follow the best free setup measured on 59 historical fixes: three samples of the recall prompt.
        # The workflow sets MODEL_DEADLINE when the job starts, so a slow model download cannot use up the budget.
        deadline = _setting("MODEL_DEADLINE", "0", int)
        budget = min(BUDGET_SECONDS, max(0, deadline - time.time())) if deadline else BUDGET_SECONDS
        report = scan(pr_bot.request, number, _setting("MODEL_PROVIDER", "ollama"), os.environ["MODEL"],
                      samples=_setting("MODEL_SAMPLES", "3", int), prompt=_setting("MODEL_PROMPT", "recall"),
                      temperature=_setting("MODEL_TEMPERATURE", "0.7", _temperature), budget=budget,
                      reason=_setting("MODEL_REASON", "false").lower() == "true")
        body = render(report, os.environ["GITHUB_REPOSITORY"])
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as summary:
            print(render(report, os.environ["GITHUB_REPOSITORY"], limit=None), file=summary)
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as stream:
            print("review=" + json.dumps({"sha": report["sha"], "body": body}), file=stream)
    elif mode == "publish":
        data = json.loads(os.environ["REVIEW"])
        try:
            pr_bot.publish(number, data["sha"], data["body"], marker=MARKER)
        except ValueError as error:
            # A newer commit or a merge made this review stale. Posting nothing is the right result, not a failure.
            if str(error) != STALE:
                raise
            print("The pull request moved on while the model reviewed it. Nothing was posted.")
    else:
        raise ValueError("Choose scan or publish.")


if __name__ == "__main__":
    main(sys.argv[1])
