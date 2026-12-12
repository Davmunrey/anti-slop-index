#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Compare review/score.js with Python. Needs Node 18+ to run JavaScript.

    python3 scripts/check_web_rules.py          # labeled examples and edge cases
    python3 scripts/check_web_rules.py --evals  # include the archived model outputs
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import unicodedata
from pathlib import Path

import web_rules
from web_rules import slop_score

ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT / "scripts" / "review" / "score.js"
DRIVER = """
const {bundle, cases} = JSON.parse(require('node:fs').readFileSync(0, 'utf8'));
for (const [domain, text] of cases) {
  console.log(JSON.stringify(score(text, domain, bundle)));
}
"""


def cases(rules: dict, evals: bool):
    for domain, data in rules.items():
        for rule in data["rules"]:
            for key in ("should_match", "should_not_match"):
                for n, text in enumerate(rule[key], 1):
                    yield f"{rule['id']} {key} {n}", domain, text
    yield "empty", "writing", ""
    yield "astral offsets", "writing", "🚲 Bike.\n🚆 Train.\nIt's worth noting that I hope this helps."
    yield "masked offsets", "writing", "<!-- 🚲 --><!-- 🚆 -->\nI hope this helps."
    yield "Turkish I", "writing-tr", "SADECE HIZLI DEĞİL, AYNI ZAMANDA"
    yield "NFC offsets", "writing-es", "Cafe\u0301. El cambio no es solo técnico, es cultural."
    yield "masked text", "writing", (
        "---\ntitle: In conclusion\n---\n<!-- I hope this helps -->\n"
        "~~~\nI hope this helps\n~~~\nhttps://field.test/game-changer\n"
        "slop-ignore-start\nI hope this helps\nslop-ignore-end\nI hope this helps."
    )
    yield "many hits", "writing", "I hope this helps.\n" * 24
    yield "rounding", "writing", "word " * 366 + "—\n" * 4
    if evals:
        for path in sorted((ROOT / "evals" / "results").rglob("*")):
            # Treat archived model outputs as plain text, never as scripts.
            if path.parent.name in rules and path.is_file():
                yield str(path.relative_to(ROOT)), path.parent.name, path.read_text(encoding="utf-8")


def expected(text: str, domain: str, rules: dict) -> dict:
    text = unicodedata.normalize("NFC", text)
    report = slop_score.score_text(text, domain, rules)
    by_id = {rule["id"]: rule for rule in rules["rules"]}
    for finding in report["findings"] + report["notices"]:
        hits = slop_score.find_hits(text, by_id[finding["id"]], report["unit"])
        # The web view offers up to 20 selectable matches. The CLI shows three.
        examples = finding["examples"]
        for n, match in enumerate(hits[:20]):
            if n >= len(examples):
                sample = "[redacted]" if finding["id"] == "P003" else " ".join(match.group().split())[:70]
                examples.append({"line": text.count("\n", 0, match.start()) + 1, "text": sample})
            examples[n]["start"] = len(text[:match.start()].encode("utf-16-le")) // 2
            examples[n]["end"] = len(text[:match.end()].encode("utf-16-le")) // 2
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evals", action="store_true", help="include archived outputs")
    args = parser.parse_args()
    rules = {domain: slop_score.load_rules(domain) for domain in slop_score.available_domains()}
    items = list(cases(rules, args.evals))
    payload = {"bundle": web_rules.bundle(), "cases": [(d, t) for _, d, t in items]}
    source = ENGINE.read_text(encoding="utf-8") + DRIVER
    output = subprocess.run(["node", "-e", source], input=json.dumps(payload),
                            stdout=subprocess.PIPE, encoding="utf-8", check=True, timeout=120)
    reports = output.stdout.rstrip("\n").split("\n")
    if len(reports) != len(items):
        sys.exit(f"Expected {len(items)} reports, got {len(reports)}.")
    failures = 0
    for (name, domain, text), line in zip(items, reports):
        wanted = expected(text, domain, rules[domain])
        actual = json.loads(line)
        if wanted != actual:
            failures += 1
            if failures <= 10:
                print(name, file=sys.stderr)
                for key in sorted(wanted.keys() | actual.keys()):
                    if wanted.get(key) != actual.get(key):
                        print(f"  {key}: Python {str(wanted.get(key))[:400]}, "
                              f"browser {str(actual.get(key))[:400]}", file=sys.stderr)
    print(f"{len(items)} browser scores checked, {failures} differences")
    return int(failures > 0)


if __name__ == "__main__":
    sys.exit(main())
