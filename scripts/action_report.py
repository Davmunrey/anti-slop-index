# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Run the bundled scorer once. Keep source excerpts out of GitHub logs and job summaries."""
from __future__ import annotations

import io
import json
import math
import os
import re
import runpy
import secrets
import sys
import tempfile
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path


def arguments() -> list[str]:
    raw = os.environ.get("SLOP_PATHS", ".").strip()
    array = raw.startswith("[") and (raw.endswith("]") or raw[1:].lstrip().startswith('"'))
    paths = json.loads(raw) if array else raw.split()
    if not paths or any(not isinstance(p, str) or not p or "\0" in p for p in paths):
        raise ValueError("paths must contain one or more nonempty file or folder names")
    since = os.getenv("SLOP_SINCE", "")
    if since.startswith("-"):
        raise ValueError("changed-since must be a Git reference")
    limit = os.getenv("SLOP_MAX", "")
    if limit and (not math.isfinite(float(limit)) or float(limit) < 0):
        raise ValueError("max-score must be a finite nonnegative number")
    args = ["--json"]
    for flag, value in (("domain", os.getenv("SLOP_DOMAIN")), ("max-score", limit),
                        ("changed-since", since)):
        if value:
            args.append(f"--{flag}={value}")
    for rule in re.split(r"[,\s]+", os.getenv("SLOP_IGNORE", "")):
        if rule:
            args.append(f"--ignore-rule={rule}")
    return [*args, "--", *paths]


def describe(results: list[dict]) -> str:
    lines = []
    for result in sorted(results, key=lambda row: -row["score"]):
        name = json.dumps(result["file"], ensure_ascii=False)
        per = "1,000 words" if result["unit"] == "words" else "100 lines"
        unit = result["unit"][:-1] if result["size"] == 1 else result["unit"]
        lines.append(f'{name}  [{result["domain"]}]  {result["size"]} {unit}  '
                     f'score {result["score"]} per {per}')
        for hit in result["findings"] + result["notices"]:
            examples = ", ".join(f'L{e["line"]}' for e in hit["examples"])
            note = " (not scored)" if "weighted" not in hit else ""
            lines.append(f'  {hit["id"]}  x{hit["hits"]}  {hit["title"]}{note}  {examples}')
    return "\n".join(lines) or "Nothing to score."


def publish(text: str) -> None:
    # Even filenames and Git diagnostics can contain runner commands or Markdown fences.
    token = secrets.token_hex(24)
    print(f"::stop-commands::{token}\n{text}\n::{token}::")
    if os.getenv("GITHUB_STEP_SUMMARY"):
        # Stay under the runner's 1 MiB per-step limit. The complete report is in the log.
        # A run of three backticks in a filename or error must not end the code block.
        safe = re.sub(r"`{3,}", lambda m: "\u02CB" * len(m[0]), text)
        data = safe.encode("utf-8", "replace")
        if len(data) > 900_000:
            data = data[:900_000] + b"\nSee the step log for the full report."
        body = data.decode("utf-8", "replace")
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as file:
            file.write(f"### Slop score\n\n```text\n{body}\n```\n")


def main(script: Path) -> int:
    try:
        args = arguments()
        sarif = os.getenv("SLOP_SARIF", "false").strip().lower()
        if sarif not in ("true", "false"):
            raise ValueError("sarif must be true or false")
    except ValueError as exc:
        publish(f"Invalid Action input: {exc}")
        return 2

    # Load the scorer shipped with the action, independent of the checkout being scored.
    sys.path.insert(0, str(script.parent))
    score = runpy.run_path(str(script))["main"]
    report = None
    if sarif == "true":
        folder = tempfile.mkdtemp(prefix="anti-slop-", dir=os.getenv("RUNNER_TEMP"))
        report = Path(folder) / "results.sarif"

    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        try:
            status = score(args, sarif_path=report)
        except SystemExit as exc:  # argparse reports a usage error
            status = exc.code
    if status not in (0, 1):
        publish(err.getvalue().strip() or "Scoring failed.")
        return status
    results = json.loads(out.getvalue())
    count = len({r["file"] for r in results})
    worst = max((r["score"] for r in results), default=0)
    if os.getenv("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as file:
            file.write(f"files-scored={count}\nworst-score={worst}\nsarif-file={report or ''}\n")
    lines = [f"Files scored: {count}. Highest score: {worst}."]
    if os.getenv("SLOP_SINCE"):
        lines.append("Only lines added or changed since " + os.environ["SLOP_SINCE"] + " count.")
    if os.getenv("SLOP_IGNORE"):
        lines.append("Ignored rules: " + os.environ["SLOP_IGNORE"])
    if status == 1:
        lines.append("Score above the limit of " + os.environ["SLOP_MAX"] + ".")
    if err.getvalue():
        lines.append(err.getvalue().strip())
    publish("\n".join(lines) + "\n\n" + describe(results))
    return status


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1])))
