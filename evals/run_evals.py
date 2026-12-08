#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Measure a skill: run each prompt with and without it, score both, print the difference.

    python3 evals/run_evals.py --domain writing
    python3 evals/run_evals.py --domain design --runs 3 --model sonnet
    python3 evals/run_evals.py --dry-run
    python3 evals/run_evals.py --dump-jobs > jobs.json     # run them with any model yourself
    python3 evals/run_evals.py --score evals/runs/my-run   # score replies you saved

Each prompt runs through the `claude` command line tool twice: once with a
neutral system prompt (baseline) and once with the skill appended. A prompts
file can set its own neutral system prompt in "system". Tools,
user settings, memory and installed skills are switched off so the skill text
is the only difference. Replies are saved under evals/runs/ and scored with
scorer/slop_score.py. This spends tokens on your own account: one model call
per prompt, per arm, per run.

To use another model or agent, take the prompts and system texts from
--dump-jobs, save each reply as <area>/<prompt id>.<baseline|skill>.<run>.<ext>
inside one folder, and pass that folder to --score.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import statistics
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scorer"))
import slop_score  # noqa: E402

PROMPTS_DIR = ROOT / "evals" / "prompts"
SKILLS_DIR = ROOT / "skills"
BASE_SYSTEM = "You are a helpful assistant. Reply with the requested content only."
FENCE = re.compile(r"```[\w+-]*\n(.*?)```", re.S)
PROSE_EXTS = {"md", "txt"}


def skill_body(domain: str) -> str:
    text = (SKILLS_DIR / f"anti-slop-{domain}" / "SKILL.md").read_text(encoding="utf-8")
    return re.sub(r"\A---\n.*?\n---\n", "", text, flags=re.S).strip()


def extract(reply: str, ext: str) -> str:
    """For code-like prompts keep the largest fenced block; prose is kept whole."""
    if ext in PROSE_EXTS:
        return reply
    blocks = FENCE.findall(reply)
    return max(blocks, key=len) if blocks else reply


def call_model(prompt: str, system: str, model: str | None, timeout: int) -> str:
    command = ["claude", "-p", prompt, "--safe-mode", "--tools", "", "--strict-mcp-config",
               "--no-session-persistence", "--system-prompt", system]
    if model:
        command += ["--model", model]
    done = subprocess.run(command, capture_output=True, text=True, timeout=timeout)
    if done.returncode != 0:
        raise RuntimeError(done.stderr.strip() or done.stdout.strip() or "claude exited with an error")
    return done.stdout


def run_one(job: dict, args, out_dir: Path) -> dict:
    target = out_dir / job["domain"] / f"{job['id']}.{job['arm']}.{job['run']}.{job['ext']}"
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        reply = call_model(job["prompt"], job["system"], args.model, args.timeout)
    except (RuntimeError, subprocess.TimeoutExpired) as exc:
        return {**job, "error": str(exc)[:300]}
    content = extract(reply, job["ext"])
    target.write_text(content, encoding="utf-8")
    return {**job, **scored(content, job["domain"], target.relative_to(out_dir))}


def scored(content: str, domain: str, file: Path) -> dict:
    """Score one reply. The path is kept relative to the run folder, so the folder can move."""
    result = slop_score.score_text(content, domain)
    entry = {"score": result["score"], "size": result["size"],
             "top": [f"{f['id']} x{f['hits']}" for f in result["findings"][:3]],
             "file": file.as_posix()}
    if result.get("notices"):
        entry["notices"] = [f"{n['id']} x{n['hits']}" for n in result["notices"]]
    return entry


def build_jobs(domains: list[str], args) -> list[dict]:
    jobs = []
    for domain in domains:
        spec = json.loads((PROMPTS_DIR / f"{domain}.json").read_text(encoding="utf-8"))
        base = spec.get("system", BASE_SYSTEM)  # an area can set its own neutral instruction
        with_skill = base + "\n\n" + skill_body(domain)
        for item in spec["prompts"]:
            if args.only and item["id"] not in args.only:
                continue
            for run in range(1, args.runs + 1):
                for arm, system in (("baseline", base), ("skill", with_skill)):
                    jobs.append({"domain": domain, "id": item["id"], "ext": item.get("ext", "md"),
                                 "prompt": item["prompt"], "arm": arm, "run": run, "system": system})
    return jobs


def score_saved(folder: Path) -> list[dict]:
    """Score replies produced elsewhere. Files: <area>/<prompt id>.<arm>.<run>.<ext>."""
    results = []
    for path in sorted(folder.glob("*/*.*.*.*")):
        pid, arm, run, ext = path.name.rsplit(".", 3)
        domain = path.parent.name
        if arm not in ("baseline", "skill") or domain not in slop_score.available_domains():
            continue
        content = extract(path.read_text(encoding="utf-8"), ext)
        results.append({"domain": domain, "id": pid, "arm": arm, "run": int(run), "ext": ext,
                        **scored(content, domain, path.relative_to(folder))})
    return results


def finish(results: list[dict], out_dir: Path) -> None:
    table = summarize(results)
    (out_dir / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    (out_dir / "results.md").write_text(table + "\n", encoding="utf-8")
    print(table)
    print("\nLower is better. Scores are weighted hits per 1,000 words (prose) or per 100 lines.")
    if any(r.get("run", 1) > 1 for r in results):
        print("Each score is the mean of the runs. The bracket gives the lowest and highest run.")


def spread(mean: float, values: list[float]) -> str:
    """The mean, followed by the lowest and highest value when there are several."""
    if len(values) < 2:
        return f"{mean:.1f}"
    return f"{mean:.1f} ({min(values):.1f} to {max(values):.1f})"


def summarize(results: list[dict]) -> str:
    """Markdown table: score per prompt and arm, and the size of the replies.

    With several runs a score is the mean of the runs, followed by the lowest and
    highest run. For an area, a run's value is the mean of its prompts in that run.
    """
    lines = ["| Area | Prompt | Baseline | With skill | Change | Size, baseline to skill |",
             "|---|---|---|---|---|---|"]
    by_domain: dict[str, dict[str, list[float]]] = {}
    keys = sorted({(r["domain"], r["id"]) for r in results})
    for domain, pid in keys:
        rows = {arm: [r for r in results
                      if (r["domain"], r["id"], r["arm"]) == (domain, pid, arm) and "score" in r]
                for arm in ("baseline", "skill")}
        if not rows["baseline"] or not rows["skill"]:
            lines.append(f"| {domain} | {pid} | failed | failed | | |")
            continue
        base, skill = (statistics.mean(r["score"] for r in rows[arm]) for arm in ("baseline", "skill"))
        size_base, size_skill = (statistics.mean(r["size"] for r in rows[arm])
                                 for arm in ("baseline", "skill"))
        cells = {arm: spread(mean, [r["score"] for r in rows[arm]])
                 for arm, mean in (("baseline", base), ("skill", skill))}
        lines.append(f"| {domain} | {pid} | {cells['baseline']} | {cells['skill']} | "
                     f"{skill - base:+.1f} | {size_base:.0f} to {size_skill:.0f} |")
        totals = by_domain.setdefault(domain, {"baseline": [], "skill": [], "size_base": [],
                                               "size_skill": [], "runs": {}})
        totals["baseline"].append(base)
        totals["skill"].append(skill)
        totals["size_base"].append(size_base)
        totals["size_skill"].append(size_skill)
        for arm in ("baseline", "skill"):
            for r in rows[arm]:
                totals["runs"].setdefault((arm, r.get("run", 1)), []).append(r["score"])
    for domain, totals in by_domain.items():
        base, skill = statistics.mean(totals["baseline"]), statistics.mean(totals["skill"])
        unit = slop_score.load_rules(domain)["unit"]
        cells = {arm: spread(mean, [statistics.mean(scores) for (run_arm, _), scores
                                    in sorted(totals["runs"].items()) if run_arm == arm])
                 for arm, mean in (("baseline", base), ("skill", skill))}
        lines.append(f"| **{domain}** | **mean of {len(totals['baseline'])}** | "
                     f"**{cells['baseline']}** | **{cells['skill']}** | **{skill - base:+.1f}** | "
                     f"**{statistics.mean(totals['size_base']):.0f} to "
                     f"{statistics.mean(totals['size_skill']):.0f} {unit}** |")
    return "\n".join(lines)


def main() -> int:
    available = sorted(p.stem for p in PROMPTS_DIR.glob("*.json")
                       if (SKILLS_DIR / f"anti-slop-{p.stem}" / "SKILL.md").exists())
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--domain", action="append", choices=available,
                        help="area to run; repeat for several (default: all)")
    parser.add_argument("--only", action="append", help="run only this prompt id; repeatable")
    parser.add_argument("--runs", type=int, default=1, help="repetitions per prompt and arm")
    parser.add_argument("--model", help="model alias or id passed to claude (default: your default)")
    parser.add_argument("--jobs", type=int, default=4, help="model calls to run at once")
    parser.add_argument("--timeout", type=int, default=600, help="seconds allowed per call")
    parser.add_argument("--dry-run", action="store_true", help="list what would run and stop")
    parser.add_argument("--dump-jobs", action="store_true",
                        help="print every prompt and system text as JSON and stop")
    parser.add_argument("--score", metavar="FOLDER", help="score replies already saved in FOLDER")
    args = parser.parse_args()

    if args.score:
        folder = Path(args.score)
        results = score_saved(folder)
        if not results:
            print(f"no replies found in {folder} (expected <area>/<id>.<arm>.<run>.<ext>)", file=sys.stderr)
            return 2
        finish(results, folder)
        return 0

    jobs = build_jobs(args.domain or available, args)
    if args.dump_jobs:
        print(json.dumps(jobs, indent=2))
        return 0
    if args.dry_run:
        for job in jobs:
            print(f"{job['domain']:<8} {job['id']:<28} {job['arm']:<8} run {job['run']}")
        print(f"\n{len(jobs)} model calls")
        return 0
    if not shutil.which("claude"):
        print("The `claude` command was not found. Install Claude Code, or score saved outputs "
              "yourself with scorer/slop_score.py.", file=sys.stderr)
        return 2

    out_dir = ROOT / "evals" / "runs" / datetime.now().strftime("%Y%m%d-%H%M%S")
    print(f"{len(jobs)} model calls, saving replies to {out_dir.relative_to(ROOT)}/", file=sys.stderr)
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = list(pool.map(lambda job: run_one(job, args, out_dir), jobs))

    for failed in (r for r in results if "error" in r):
        print(f"failed: {failed['domain']}/{failed['id']} ({failed['arm']}): {failed['error']}",
              file=sys.stderr)
    if any("Not logged in" in r.get("error", "") for r in results):
        print("The claude command is not logged in. Run `claude` once and sign in, or produce the "
              "replies another way and use --score.", file=sys.stderr)
    for result in results:
        result.pop("system", None)
    finish(results, out_dir)
    return 1 if any("error" in r for r in results) else 0


if __name__ == "__main__":
    sys.exit(main())
