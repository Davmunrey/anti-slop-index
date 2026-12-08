#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Rebuild the generated parts of README.md: the index tables, the skills table and the eval summary.

    python3 scripts/build_index.py          # rewrite README.md
    python3 scripts/build_index.py --check  # exit 1 if README.md is out of date
"""
from __future__ import annotations

import json
import re
import statistics
import sys

from common import (README, SKILLS_DIR, RULES_DIR, entry_name, entry_url, load_config,
                    load_entries)

START, END = "<!-- index:start -->", "<!-- index:end -->"
SKILLS_START, SKILLS_END = "<!-- skills:start -->", "<!-- skills:end -->"
EVALS_START, EVALS_END = "<!-- evals:start -->", "<!-- evals:end -->"
RESULTS_DIR = README.parent / "evals" / "results"
TIER_ORDER = {"core": 0, "notable": 1, "niche": 2}
BEST_KNOWN = 20   # rows in the cross-area table of most-starred repositories


def stars_text(entry: dict) -> str:
    stars = (entry.get("stats") or {}).get("stars")
    if stars is None:
        return "n/a"
    return f"{stars / 1000:.1f}k" if stars >= 1000 else str(stars)


def cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def row(entry: dict, with_language: bool) -> str:
    link = f"[{entry_name(entry)}]({entry_url(entry)})"
    if entry["tier"] == "core":
        link = f"**{link}**"
    if (entry.get("stats") or {}).get("archived"):
        link += " (archived)"
    what = f"{cell(entry['summary'])} _{cell(entry['verdict'])}_"
    evidence = "" if entry["evidence"] == "none" else entry["evidence"]
    columns = [link, what, entry["kind"], evidence, entry["license"], stars_text(entry)]
    if with_language:
        columns.insert(2, ", ".join(entry.get("languages", [])))
    return "| " + " | ".join(columns) + " |"


def table(entries: list[dict], with_language: bool = False) -> list[str]:
    header = ["Repository", "What it does", "Kind", "Evidence", "License", "Stars"]
    if with_language:
        header.insert(2, "Language")
    entries = sorted(entries, key=lambda e: (TIER_ORDER[e["tier"]],
                                             -((e.get("stats") or {}).get("stars") or 0)))
    return (["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
            + [row(e, with_language) for e in entries])


def anchor(title: str) -> str:
    """The anchor GitHub gives a heading."""
    return re.sub(r"[^a-z0-9 -]", "", title.lower()).replace(" ", "-")


def best_known(entries: list[dict], config: dict, count: int = BEST_KNOWN) -> list[str]:
    """The most-starred repositories across every area, one row per repository."""
    titles = {d["id"]: d["title"] for d in config["domains"]}
    by_repo: dict[str, list[dict]] = {}
    for entry in entries:
        if entry.get("repo") and (entry.get("stats") or {}).get("stars"):
            by_repo.setdefault(entry["repo"].lower(), []).append(entry)
    top = sorted(by_repo.values(), key=lambda group: -group[0]["stats"]["stars"])[:count]
    out = ["### Best known", "",
           f"The {len(top)} most-starred repositories in the index, with our verdict on each. "
           "Stars measure reach. In our reading they did not track how well the rules work, "
           "so read the verdict before the number.", "",
           "| Repository | Area | Stars | Our verdict |", "|---|---|---|---|"]
    for group in top:
        first = group[0]
        name = first["repo"]
        areas = ", ".join(dict.fromkeys(titles[e["domain"]] for e in group))
        link = f"[{name}](https://github.com/{name})"
        if any(e["tier"] == "core" for e in group):
            link = f"**{link}**"
        part = " (one folder)" if first.get("path") else ""
        out.append(f"| {link} | {areas} | {stars_text(first)} | {cell(first['verdict'])}{part} |")
    return out + ["", "Where an entry is one folder of a larger repository, the count is for the "
                  "whole repository and the verdict is for the folder.", ""]


def render() -> str:
    config = load_config()
    entries = [entry for _, entry in load_entries()]
    checked = max(((e.get("stats") or {}).get("checked", "") for e in entries), default="")
    used = [d for d in config["domains"] if any(e["domain"] == d["id"] for e in entries)]
    out = [START, "",
           f"{len(entries)} entries in {len(used)} areas. Star counts last refreshed {checked}. "
           "Bold entries are the ones to read first.", "",
           " · ".join(f"[{d['title']}](#{anchor(d['title'])}) "
                      f"({sum(e['domain'] == d['id'] for e in entries)})" for d in used), ""]
    out += best_known(entries, config)
    for domain in used:
        mine = [e for e in entries if e["domain"] == domain["id"]]
        english = [e for e in mine if "en" in e.get("languages", ["en"])]
        other = [e for e in mine if e not in english]
        out += [f"### {domain['title']}", "", domain["blurb"], ""]
        links = []
        if (SKILLS_DIR / f"anti-slop-{domain['id']}" / "SKILL.md").exists():
            links.append(f"Distilled skill: [`anti-slop-{domain['id']}`]"
                         f"(skills/anti-slop-{domain['id']}/SKILL.md)")
        if (RULES_DIR / f"{domain['id']}.json").exists():
            links.append(f"Scorer rules: [`{domain['id']}.json`](scorer/rules/{domain['id']}.json)")
        if links:
            out += [" · ".join(links), ""]
        if english:
            out += table(english) + [""]
        if other:
            out += ["Other languages:", ""] + table(other, with_language=True) + [""]
        if domain.get("note"):
            out += [domain["note"], ""]
    out.append(END)
    return "\n".join(out)


def render_skills() -> str:
    """Table of the skills in skills/, from each SKILL.md's front matter."""
    rows = ["| Skill | Use it when you are | Words |", "|---|---|---|"]
    for skill in sorted(SKILLS_DIR.glob("*/SKILL.md")):
        text = skill.read_text(encoding="utf-8")
        front, body = text.split("\n---\n", 1)
        description = next((line.split(":", 1)[1].strip() for line in front.splitlines()
                            if line.startswith("description:")), "")
        first = description.split(". ")[0].rstrip(".")
        if first.lower().startswith("use when "):
            first = first[len("use when "):]
        name = skill.parent.name
        rows.append(f"| [`{name}`](skills/{name}/SKILL.md) | {cell(first)} | {len(body.split())} |")
    return "\n".join([SKILLS_START, ""] + rows + ["", SKILLS_END])


def eval_runs() -> list[tuple[str, list[dict]]]:
    """The published runs to summarise, as (run folder, results) pairs.

    The base is the newest run that covers the most areas. An area it does not cover comes from
    the newest run that does. A run of one area that the base already covers, such as a rerun of
    the reply-style prompts, has its own notes and is not shown here.
    """
    if not RESULTS_DIR.exists():
        return []
    runs = [(p.parent.name, json.loads(p.read_text(encoding="utf-8")))
            for p in sorted(RESULTS_DIR.glob("*/results.json"))]
    if not runs:
        return []
    covers = {name: {r["domain"] for r in results} for name, results in runs}
    base = max(runs, key=lambda run: (len(covers[run[0]]), run[0]))
    chosen, seen = [base], set(covers[base[0]])
    for name, results in sorted(runs, key=lambda run: run[0], reverse=True):
        if covers[name] - seen:
            chosen.append((name, [r for r in results if r["domain"] not in seen]))
            seen |= covers[name]
    return chosen


def render_evals() -> str:
    """Summary of the published eval runs in evals/results/: one row per area."""
    chosen = eval_runs()
    if not chosen:
        return "\n".join([EVALS_START, "", "No published run yet.", "", EVALS_END])
    titles = {d["id"]: d["title"] for d in load_config()["domains"]}
    rows = ["| Area | Prompts | Score without the skill | Score with it | Size of the replies |",
            "|---|---|---|---|---|"]
    results = [r for _, rs in chosen for r in rs]
    for domain in [d for d in titles if any(r["domain"] == d for r in results)]:
        mine = [r for r in results if r["domain"] == domain and "score" in r]
        unit = json.loads((RULES_DIR / f"{domain}.json").read_text(encoding="utf-8"))["unit"]
        mean, cell = {}, {}
        for arm in ("baseline", "skill"):
            per_prompt: dict[str, list[dict]] = {}
            per_run: dict[int, list[float]] = {}
            for r in (r for r in mine if r["arm"] == arm):
                per_prompt.setdefault(r["id"], []).append(r)
                per_run.setdefault(r.get("run", 1), []).append(r["score"])
            # statistics.mean is exact. The built-in sum() of floats changed in Python 3.12,
            # and a mean that lands on a rounding boundary then printed differently by version.
            scores = [statistics.mean(x["score"] for x in rs) for rs in per_prompt.values()]
            sizes = [statistics.mean(x["size"] for x in rs) for rs in per_prompt.values()]
            mean[arm] = (statistics.mean(scores), statistics.mean(sizes), len(scores))
            by_run = [statistics.mean(values) for values in per_run.values()]
            cell[arm] = f"{mean[arm][0]:.1f}"
            if len(by_run) > 1:
                cell[arm] += f" ({min(by_run):.1f} to {max(by_run):.1f})"
        rows.append(f"| {titles[domain]} | {mean['baseline'][2]} | {cell['baseline']} | "
                    f"{cell['skill']} | {mean['baseline'][1]:.0f} to {mean['skill'][1]:.0f} {unit} |")
    notes = []
    for i, (name, rs) in enumerate(chosen):
        link = f"[`{name}`](evals/results/{name}/)"
        run_count = max(r.get("run", 1) for r in rs)
        runs_text = f", {run_count} runs per prompt" if run_count > 1 else ""
        if i == 0:
            notes.append(f"Run {link}{runs_text}.")
        else:
            areas = ", ".join(dict.fromkeys(titles[r["domain"]] for r in rs))
            notes.append(f"{areas}: run {link}{runs_text}.")
    multi = any(max(r.get("run", 1) for r in rs) > 1 for _, rs in chosen)
    tail = ("Each score is the mean of the runs, and the bracket gives the lowest and highest run. "
            if multi else "")
    return "\n".join([EVALS_START, ""] + rows + [
        "", " ".join(notes) + " " + tail + "Lower scores are better. Every reply is in the run's "
        "folder, with the table for each prompt.", "", EVALS_END])


def replace_region(text: str, start: str, end: str, block: str) -> str:
    if start not in text or end not in text:
        return text
    before, rest = text.split(start, 1)
    return before + block + rest.split(end, 1)[1]


def apply(text: str) -> str:
    """README text with both generated regions brought up to date."""
    text = replace_region(text, START, END, render())
    text = replace_region(text, EVALS_START, EVALS_END, render_evals())
    return replace_region(text, SKILLS_START, SKILLS_END, render_skills())


def main() -> int:
    text = README.read_text(encoding="utf-8")
    if START not in text or END not in text:
        print(f"README.md needs the markers {START} and {END}", file=sys.stderr)
        return 2
    updated = apply(text)
    if "--check" in sys.argv:
        if updated != text:
            print("README.md is out of date: run python3 scripts/build_index.py", file=sys.stderr)
            return 1
        return 0
    README.write_text(updated, encoding="utf-8")
    print("README.md rebuilt")
    return 0


if __name__ == "__main__":
    sys.exit(main())
