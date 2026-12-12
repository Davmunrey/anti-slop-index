#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Compare paired scores and reply lengths offline, without changing a saved run.

    python3 evals/analyze.py evals/results/2026-12-08-sonnet-3runs
    python3 evals/analyze.py evals/results/2026-12-08-sonnet-3runs --domain writing --rescore --json
"""
from __future__ import annotations

import argparse
import json
import math
import random
import re
import sys
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path
from statistics import mean

from run_evals import extract, slop_score

SAMPLES = 5000
SEED = 42


@lru_cache(maxsize=None)
def rules(domain: str) -> dict:
    return slop_score.load_rules(domain)


def rescore(folder: Path, row: dict) -> dict:
    """Read only runner-style files inside the run folder. Never execute a reply."""
    ext = row.get("ext", "")
    if not isinstance(ext, str) or not re.fullmatch(r"[\w+-]+", ext):
        raise ValueError(f"invalid extension for {row['id']}")
    name = f"{row['id']}.{row['arm']}.{row['run']}.{ext}"
    relative = Path(row["domain"]) / name
    path = (folder / relative).resolve()
    if row.get("file") != relative.as_posix() or not path.is_relative_to(folder.resolve()):
        raise ValueError(f"expected a reply inside the run folder at {relative}")
    text = extract(path.read_text(encoding="utf-8"), ext)
    if not text.strip():
        raise ValueError(f"empty reply at {relative}")
    domain = row["domain"]
    scored = slop_score.score_text(text, domain, rules(domain))
    return {**row, "score": scored["score"], "size": scored["size"],
            "hits": {item["id"]: item["hits"] for item in scored["findings"]}}


def read_run(folder: Path, domains: set[str], skill_only: bool, use_current: bool) -> dict:
    source = folder / "results.json"
    rows = json.loads(source.read_text(encoding="utf-8"))
    if not isinstance(rows, list) or not rows:
        raise ValueError(f"{source} must contain a nonempty array of results")
    available = set(slop_score.available_domains())
    pairs = defaultdict(dict)
    for i, row in enumerate(rows, 1):
        where = f"{source}, result {i}"
        if not isinstance(row, dict) or row.get("arm") not in ("baseline", "skill"):
            raise ValueError(f"{where} needs a baseline or skill arm")
        domain = row.get("domain")
        if not isinstance(domain, str) or domain not in available:
            raise ValueError(f"{where} has an unknown domain")
        if (domains and domain not in domains) or (skill_only and row["arm"] != "skill"):
            continue
        pid, run = row.get("id"), row.get("run")
        if (not isinstance(pid, str) or not re.fullmatch(r"[\w.-]+", pid)
                or type(run) is not int or run < 1):
            raise ValueError(f"{where} needs a prompt id and positive run number")
        key = (domain, pid, run)
        if row["arm"] in pairs[key]:
            raise ValueError(f"{where} repeats {key} {row['arm']}")
        if "error" in row:
            raise ValueError(f"{where} failed for {key} {row['arm']}")
        if use_current:
            row = rescore(folder, row)
        score, size = row.get("score"), row.get("size")
        if (type(score) not in (int, float) or not math.isfinite(score) or score < 0
                or type(size) is not int or size < 0):
            raise ValueError(f"{where} needs a finite score and size, both nonnegative")
        pairs[key][row["arm"]] = row
    if not pairs:
        raise ValueError(f"no matching results in {source}")
    missing = domains - {key[0] for key in pairs}
    if missing:
        raise ValueError(f"missing areas in {source}: {', '.join(sorted(missing))}")
    return pairs


def interval(changes: list[float]) -> list[float] | None:
    """Percentile range of mean paired changes, sampling whole prompts with replacement."""
    if len(changes) < 2:
        return None
    rng = random.Random(SEED)
    n = len(changes)
    draws = sorted(math.fsum(rng.choices(changes, k=n)) / n for _ in range(SAMPLES))
    tail = SAMPLES // 40
    return [round(draws[tail], 4), round(draws[-tail - 1], 4)]


def compare_area(domain: str, prompts: dict, use_current: bool) -> dict:
    details = []
    hits = [Counter(), Counter()]
    for pid, pairs in sorted(prompts.items()):
        # Repetitions belong to one prompt. Give every prompt one vote in the area.
        before, after = zip(*pairs)
        scores = [mean(row["score"] for row in arm) for arm in (before, after)]
        sizes = [mean(row["size"] for row in arm) for arm in (before, after)]
        delta = round(scores[1] - scores[0], 10)
        details.append({"id": pid, "pairs": len(pairs), "before": scores[0], "after": scores[1],
                        "change": delta, "size_before": sizes[0], "size_after": sizes[1],
                        "all_zero": scores == [0, 0],
                        "outcome": "lower" if delta < 0 else "higher" if delta > 0 else "equal"})
        if use_current:
            for totals, arm in zip(hits, (before, after)):
                for row in arm:
                    totals.update(row["hits"])

    report = {"area": domain, "unit": rules(domain)["unit"], "prompts": details,
              "pairs": sum(p["pairs"] for p in details),
              "interval": interval([p["change"] for p in details])}
    for key in ("before", "after", "change", "size_before", "size_after"):
        report[key] = mean(p[key] for p in details)
    for outcome in ("lower", "equal", "higher"):
        report[outcome] = sum(p["outcome"] == outcome for p in details)
    report["all_zero"] = sum(p["all_zero"] for p in details)
    if use_current:
        titles = {r["id"]: r["title"] for r in rules(domain)["rules"]}
        report["hits"] = [{"rule": rid, "title": titles[rid],
                           "before": hits[0][rid], "after": hits[1][rid],
                           "change": hits[1][rid] - hits[0][rid]}
                          for rid in sorted(hits[0].keys() | hits[1].keys())]
    return report


def analyze(folder: Path, domains: set[str], rescore_all: bool = False,
            previous: Path | None = None) -> dict:
    use_current = rescore_all or previous is not None
    pairs = read_run(folder, domains, previous is not None, use_current)
    if previous is not None:
        areas = {key[0] for key in pairs}
        earlier = read_run(previous, areas, True, True)
        if earlier.keys() != pairs.keys():
            mismatch = min(earlier.keys() ^ pairs.keys())
            raise ValueError(f"the two skill runs have different prompts or runs at {mismatch}")
        for key in pairs:
            pairs[key]["baseline"] = earlier[key]["skill"]

    grouped = defaultdict(lambda: defaultdict(list))
    for (domain, pid, run), pair in sorted(pairs.items()):
        if set(pair) != {"baseline", "skill"}:
            raise ValueError(f"incomplete pair for {domain}/{pid}, run {run}. "
                             "For skill-only reruns, pass --previous FOLDER.")
        before, after = pair["baseline"], pair["skill"]
        for field in ("prompt", "ext"):
            if field in before and field in after and before[field] != after[field]:
                raise ValueError(f"different {field} for {domain}/{pid}, run {run}")
        grouped[domain][pid].append((before, after))

    areas = [compare_area(area, prompts, use_current) for area, prompts in grouped.items()]
    return {"before": "previous skill" if previous else "baseline", "after": "skill",
            "scores": "current" if use_current else "saved",
            "bootstrap": {"samples": SAMPLES, "seed": SEED, "unit": "prompt", "level": 0.95},
            "areas": areas, "totals": {key: sum(a[key] for a in areas)
                                      for key in ("lower", "equal", "higher", "pairs", "all_zero")}}


def markdown(report: dict) -> str:
    totals = report["totals"]
    lines = [f"Comparing {report['before']} to skill using {report['scores']} scores.",
             f"Across {totals['pairs']} pairs, the mean score per prompt was lower for "
             f"{totals['lower']}, equal for {totals['equal']} and higher for {totals['higher']}.",
             f"Every reply scored zero for {totals['all_zero']} prompts.",
             "", "| Area | Lower / equal / higher | Score | Change | 95% bootstrap range | Size |",
             "|---|---|---|---|---|---|"]
    for area in report["areas"]:
        bounds = area["interval"]
        span = f"{bounds[0]:+.2f} to {bounds[1]:+.2f}" if bounds else "one prompt"
        lines.append(f"| {area['area']} | {area['lower']} / {area['equal']} / {area['higher']} "
                     f"| {area['before']:.2f} to {area['after']:.2f} | {area['change']:+.2f} "
                     f"| {span} | {area['size_before']:.1f} to {area['size_after']:.1f} {area['unit']} |")
    lines += ["", f"Each prompt has equal weight. The range comes from {SAMPLES:,} resamples "
              f"of the prompts in each area (seed {SEED}).",
              "Scores count patterns per 1,000 words or 100 lines. Reader preference needs a separate test.",
              "", "## Paired results", "",
              "| Area | Prompt | Pairs | Score | Change | Size |", "|---|---|---|---|---|---|"]
    for area in report["areas"]:
        for p in area["prompts"]:
            lines.append(f"| {area['area']} | {p['id']} | {p['pairs']} "
                         f"| {p['before']:.2f} to {p['after']:.2f} | {p['change']:+.2f} "
                         f"| {p['size_before']:.1f} to {p['size_after']:.1f} {area['unit']} |")
    if report["scores"] == "current":
        lines += ["", "## Rule matches", "",
                  "Raw counts across all paired replies, before allowances or weights. Notices excluded.",
                  "", "| Area | Rule | Before | After | Change |", "|---|---|---|---|---|"]
        for area in report["areas"]:
            for hit in area["hits"]:
                lines.append(f"| {area['area']} | {hit['rule']} {hit['title']} | {hit['before']} "
                             f"| {hit['after']} | {hit['change']:+d} |")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folder", type=Path, help="run folder containing results.json")
    parser.add_argument("--domain", action="append", choices=slop_score.available_domains(),
                        help="include this area (repeatable)")
    parser.add_argument("--rescore", action="store_true", help="use current rules and count rule matches")
    parser.add_argument("--previous", type=Path, metavar="FOLDER",
                        help="compare two skill arms using current rules instead of a baseline")
    parser.add_argument("--json", action="store_true", help="print JSON instead of Markdown")
    args = parser.parse_args(argv)
    try:
        report = analyze(args.folder, set(args.domain or []), args.rescore, args.previous)
    except (OSError, ValueError, OverflowError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, indent=2, allow_nan=False) if args.json else markdown(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
