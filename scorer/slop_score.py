#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Count surface tells of generic AI output in prose, code, UI markup, charts and slides.

    python3 scorer/slop_score.py PATH [PATH ...]
    python3 scorer/slop_score.py draft.md --domain writing --max-score 8
    cat draft.md | python3 scorer/slop_score.py - --domain writing --json

The score is weighted hits per 1,000 words for prose and per 100 non-blank
lines for everything else. It only sees surface patterns: a low score does not
mean the work is good, and a high score means a reader will probably notice.
Rules live in scorer/rules/<domain>.json. Prose in Spanish is scored with
writing-es when the area is guessed. Standard library only.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

RULES_DIR = Path(__file__).resolve().parent / "rules"

EXT_DOMAINS = {
    ".md": ["writing"], ".mdx": ["writing"], ".txt": ["writing"], ".rst": ["writing"],
    ".html": ["design"], ".htm": ["design"], ".css": ["design"], ".scss": ["design"],
    ".vue": ["design", "shipping"], ".svelte": ["design", "shipping"], ".astro": ["design", "shipping"],
    ".jsx": ["code", "design", "shipping"], ".tsx": ["code", "design", "shipping"],
    ".py": ["code", "shipping"], ".js": ["code", "shipping"], ".mjs": ["code", "shipping"],
    ".cjs": ["code", "shipping"], ".ts": ["code", "shipping"], ".go": ["code", "shipping"],
    ".rs": ["code", "shipping"], ".java": ["code", "shipping"], ".kt": ["code", "shipping"],
    ".rb": ["code", "shipping"], ".php": ["code", "shipping"], ".swift": ["code", "shipping"],
    ".cs": ["code", "shipping"], ".c": ["code"], ".h": ["code"], ".cpp": ["code"], ".sh": ["code", "shipping"],
}
CHART_HINT = re.compile(
    r"matplotlib|seaborn|plotly|altair|bokeh|ggplot|new Chart\(|chart\.js|echarts|recharts|"
    r"\bd3\.|vega|highcharts",
    re.I,
)
SLIDE_HINT = re.compile(r"reveal\.js|class=\"slide\"|<section[^>]*data-|python-pptx|pptxgenjs|^marp:", re.I | re.M)
SKIP_DIRS = {".git", "node_modules", "dist", "build", ".venv", "venv", "__pycache__", ".next"}
MIN_UNITS = 0.2  # 200 words or 20 lines: keeps tiny inputs from producing huge scores
# Common function words, used to guess whether a prose file is in Spanish. Words that are
# also common in the other language (a, no, me, he, has) are left out of both lists.
SPANISH_WORDS = frozenset("""de la que el en y los del se las por un para con una su al lo como más pero
    sus le ya o este porque esta entre cuando muy sin sobre también hasta hay donde desde todo nos
    durante todos uno les ni contra otros ese eso ante ellos esto antes algunos qué unos otro otras
    otra él tanto esa estos mucho quienes nada muchos cual poco ella estar estas algunas algo es son
    está fue""".split())
ENGLISH_WORDS = frozenset("""the of and to in is that it for was on are with as be this by at or from
    have an not but which you they we his her their had were been will would can""".split())
MIN_GUESS_WORDS = 50

_FENCE = re.compile(r"^(```|~~~).*?^\1[^\n]*$", re.M | re.S)
_FRONTMATTER = re.compile(r"\A---\n.*?\n---\n", re.S)
_INLINE_CODE = re.compile(r"`[^`\n]+`")
_URL = re.compile(r"https?://\S+")
_HTML_COMMENT = re.compile(r"<!--.*?-->", re.S)
_IGNORE = re.compile(r"slop-ignore-start.*?slop-ignore-end", re.S)
_WORD = re.compile(r"[^\W_]+(?:['’-][^\W_]+)*")


def _blank(match: re.Match) -> str:
    """Replace a match with spaces, keeping newlines so line numbers survive."""
    return re.sub(r"[^\n]", " ", match.group(0))


def raw_view(text: str) -> str:
    return _IGNORE.sub(_blank, text)


def prose_view(text: str) -> str:
    """Text a reader sees: no code, URLs, comments or front matter; quotes straightened."""
    text = raw_view(text)
    for pattern in (_FRONTMATTER, _FENCE, _HTML_COMMENT, _INLINE_CODE, _URL):
        text = pattern.sub(_blank, text)
    return text.translate({0x2019: "'", 0x2018: "'", 0x201C: '"', 0x201D: '"'})


def compile_rule(rule: dict) -> re.Pattern:
    flags = re.M
    for ch in rule.get("flags", "i"):
        flags |= {"i": re.I, "s": re.S, "x": re.X}[ch]
    if "ignore" in rule:
        re.compile(rule["ignore"], flags)  # fail early, like the main pattern
    if "phrases" in rule:
        alternatives = []
        for phrase in rule["phrases"]:
            stem = re.escape(phrase.rstrip("*")).replace("\\ ", r"\s+")
            alternatives.append(stem + (r"\w*" if phrase.endswith("*") else ""))
        alternatives.sort(key=len, reverse=True)
        return re.compile(r"(?<![\w-])(?:" + "|".join(alternatives) + r")(?![\w-])", flags)
    return re.compile(rule["regex"], flags)


def available_domains() -> list[str]:
    return sorted(p.stem for p in RULES_DIR.glob("*.json"))


def load_rules(domain: str) -> dict:
    data = json.loads((RULES_DIR / f"{domain}.json").read_text(encoding="utf-8"))
    for rule in data["rules"]:
        rule["_re"] = compile_rule(rule)
    return data


def find_hits(text: str, rule: dict, unit: str) -> list[re.Match]:
    scope = rule.get("scope") or ("prose" if unit == "words" else "raw")
    view = prose_view(text) if scope == "prose" else raw_view(text)
    hits = list(rule["_re"].finditer(view))
    if hits and rule.get("ignore"):
        # A hit that starts inside a match of the rule's ignore pattern does not count.
        spans = [m.span() for m in re.compile(rule["ignore"], rule["_re"].flags).finditer(view)]
        hits = [h for h in hits if not any(a <= h.start() < b for a, b in spans)]
    return hits


def score_text(text: str, domain: str, rules: dict | None = None) -> dict:
    rules = rules or load_rules(domain)
    unit = rules.get("unit", "lines")
    if unit == "words":
        size = len(_WORD.findall(prose_view(text)))
        units = size / 1000
    else:
        size = sum(1 for line in raw_view(text).splitlines() if line.strip())
        units = size / 100
    units = max(units, MIN_UNITS)

    findings, notices, total = [], [], 0.0
    for rule in rules["rules"]:
        hits = find_hits(text, rule, unit)
        if not hits:
            continue
        examples = [{"line": text.count("\n", 0, m.start()) + 1,
                     "text": " ".join(m.group(0).split())[:70]} for m in hits[:3]]
        if rule.get("scored", True) is False:
            # A notice: worth checking before publishing, but not a tell, so it never counts.
            notices.append({"id": rule["id"], "title": rule["title"], "hits": len(hits),
                            "examples": examples})
            continue
        counted = max(0.0, len(hits) - rule.get("allowance", 0) * units)
        weighted = counted * rule.get("weight", 1)
        total += weighted
        findings.append({
            "id": rule["id"],
            "title": rule["title"],
            "hits": len(hits),
            "weighted": round(weighted, 2),
            "examples": examples,
        })
    findings.sort(key=lambda f: (-f["weighted"], f["id"]))
    return {
        "domain": domain,
        "unit": unit,
        "size": size,
        "score": round(total / units, 1),
        "weighted_hits": round(total, 2),
        "findings": findings,
        "notices": notices,
    }


def guess_language(text: str) -> str:
    """Return "es" for prose that is clearly Spanish, else "en". Short texts count as English."""
    words = [w.lower() for w in _WORD.findall(prose_view(text))]
    if len(words) < MIN_GUESS_WORDS:
        return "en"
    spanish = sum(w in SPANISH_WORDS for w in words)
    english = sum(w in ENGLISH_WORDS for w in words)
    return "es" if spanish >= 0.15 * len(words) and spanish > 3 * english else "en"


def localise(domains: list[str], text: str) -> list[str]:
    """Swap an area for its rules in the text's language, such as writing for writing-es."""
    language = guess_language(text) if "writing" in domains else "en"
    if language == "en":
        return domains
    have = set(available_domains())
    return [f"{d}-{language}" if f"{d}-{language}" in have else d for d in domains]


def detect_domains(path: Path, text: str) -> list[str]:
    domains = list(EXT_DOMAINS.get(path.suffix.lower(), []))
    have = set(available_domains())
    if path.suffix.lower() not in (".md", ".mdx", ".txt", ".rst"):
        if CHART_HINT.search(text):
            domains.append("dataviz")
        if SLIDE_HINT.search(text):
            domains.append("slides")
    elif SLIDE_HINT.search(text):
        domains.append("slides")
    return localise([d for d in dict.fromkeys(domains) if d in have], text)


def iter_files(paths: list[str]):
    for raw in paths:
        path = Path(raw)
        if path.is_dir():
            for child in sorted(path.rglob("*")):
                if child.is_file() and not (set(child.parts) & SKIP_DIRS) \
                        and child.suffix.lower() in EXT_DOMAINS:
                    yield child
        else:
            yield path


def format_report(name: str, result: dict, top: int) -> str:
    per = "1,000 words" if result["unit"] == "words" else "100 lines"
    lines = [f"{name}  [{result['domain']}]  {result['size']} {result['unit']}  "
             f"score {result['score']} per {per}"]
    for finding in result["findings"][:top]:
        examples = "; ".join(f"L{e['line']} \"{e['text']}\"" for e in finding["examples"])
        lines.append(f"  {finding['id']:<5} x{finding['hits']:<3} {finding['title']}: {examples}")
    hidden = len(result["findings"]) - top
    if hidden > 0:
        lines.append(f"  ... {hidden} more rules matched (use --top to see them)")
    for notice in result.get("notices", []):
        examples = "; ".join(f"L{e['line']} \"{e['text']}\"" for e in notice["examples"])
        lines.append(f"  {notice['id']:<5} x{notice['hits']:<3} {notice['title']} (not scored): {examples}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("paths", nargs="*", help="files or folders; '-' reads stdin")
    parser.add_argument("--domain", help="comma-separated; default: guessed from each file, "
                        "with writing-es for prose in Spanish")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    parser.add_argument("--max-score", type=float, help="exit 1 if any file scores above this")
    parser.add_argument("--top", type=int, default=12, help="rules to show per file")
    parser.add_argument("--list-rules", action="store_true", help="print every rule and exit")
    args = parser.parse_args(argv)

    if args.list_rules:
        for domain in available_domains():
            for rule in load_rules(domain)["rules"]:
                weight = "-" if rule.get("scored", True) is False else rule.get("weight", 1)
                print(f"{rule['id']:<6} {domain:<10} w={weight:<4} {rule['title']}")
        return 0
    if not args.paths:
        parser.error("give at least one path, or '-' for stdin")

    forced = [d.strip() for d in args.domain.split(",")] if args.domain else None
    unknown = set(forced or []) - set(available_domains())
    if unknown:
        parser.error(f"unknown domain {sorted(unknown)}; choose from {available_domains()}")

    cache: dict[str, dict] = {}
    results, worst = [], 0.0
    for path in iter_files(args.paths):
        if str(path) == "-":
            name, text = "<stdin>", sys.stdin.read()
            domains = forced or localise(["writing"], text)
        else:
            try:
                text = path.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError) as exc:
                print(f"skipped {path}: {exc}", file=sys.stderr)
                continue
            name, domains = str(path), forced or detect_domains(path, text)
        for domain in domains:
            rules = cache.setdefault(domain, load_rules(domain))
            result = score_text(text, domain, rules)
            result["file"] = name
            results.append(result)
            worst = max(worst, result["score"])

    if args.json:
        print(json.dumps(results, indent=2, ensure_ascii=False))
    else:
        if not results:
            print("nothing to score (no supported files found)", file=sys.stderr)
        print("\n\n".join(format_report(r["file"], r, args.top) for r in results))
    if args.max_score is not None and worst > args.max_score:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
