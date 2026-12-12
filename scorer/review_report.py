# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Rule explanations and SARIF 2.1.0 output shared by the CLI and the GitHub Action."""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from urllib.parse import quote

REPO = "https://github.com/Davmunrey/anti-slop-index"


def catalogue(directory: Path) -> dict[str, dict]:
    """Look up IDs without compiling every language's regular expressions."""
    rules = {}
    for path in sorted(directory.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        for rule in data["rules"]:
            scored = rule.get("scored", True)
            rules[rule["id"]] = {
                "domain": data["domain"], "unit": data["unit"],
                "scored": scored, "weight": rule.get("weight", 1) if scored else 0,
                "allowance": rule.get("allowance", 0),
                **{key: rule[key] for key in ("id", "title", "why", "sources",
                                              "should_match", "should_not_match")},
            }
    return rules


def explain(rule: dict) -> str:
    rate = "1,000 words" if rule["unit"] == "words" else "100 lines"
    scoring = (f"Weight {rule['weight']}, allowance {rule['allowance']} per {rate}"
               if rule["scored"] else "Notice (not scored)")
    lines = [f"{rule['id']}  [{rule['domain']}]  {rule['title']}", rule["why"], scoring]
    for label, key in (("Matches", "should_match"), ("Does not match", "should_not_match"),
                       ("Sources", "sources")):
        lines.extend(["", label])
        lines.extend("  " + item.replace("\n", "\n  ") for item in rule[key])
    return "\n".join(lines)


def _uri(name: str) -> str:
    # GitHub anchors relative URIs at the checkout. Preserve the path of a symlink.
    path = Path(name)
    if path.is_absolute():
        try:
            path = path.relative_to(Path.cwd())
        except ValueError:
            return path.as_uri()
    return quote(path.as_posix(), errors="surrogateescape")


class Sarif:
    """Group matches on the same line range. Never copy input text into a SARIF file."""

    def __init__(self, ignored: set[str]):
        self.ignored = sorted(ignored)
        self.rules = {}
        self.results = []

    def add(self, result: dict, rules: dict, locations: dict[str, list[tuple[int, int]]]):
        uri = _uri(result["file"])
        by_id = {rule["id"]: rule for rule in rules["rules"]}
        for finding in result["findings"] + result["notices"]:
            rid = finding["id"]
            rule = by_id[rid]
            if rid not in self.rules:
                self.rules[rid] = {
                    "id": rid,
                    "shortDescription": {"text": rule["title"]},
                    "fullDescription": {"text": rule["why"]},
                    "help": {"text": rule["why"] + "\n\nSources\n" + "\n".join(rule["sources"])},
                    "helpUri": f"{REPO}/blob/main/scorer/rules/{result['domain']}.json",
                }
            level = "warning" if finding.get("weighted", 0) > 0 else "note"
            for (first, last), count in Counter(locations[rid]).items():
                label = rule["title"]
                if count > 1:
                    label += f" ({count} matches)"
                if level == "note":
                    label += " (within allowance)" if "weighted" in finding else " (not scored)"
                self.results.append({
                    "ruleId": rid, "level": level,
                    "message": {"text": label + ". " + rule["why"]},
                    "locations": [{"physicalLocation": {
                        "artifactLocation": {"uri": uri},
                        "region": {"startLine": first, "endLine": last},
                    }}],
                    "properties": {"domain": result["domain"], "matches": count},
                })

    def document(self) -> dict:
        return {
            "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
            "version": "2.1.0",
            "runs": [{
                "tool": {"driver": {
                    "name": "Anti-Slop Index", "informationUri": REPO,
                    "rules": list(self.rules.values()),
                }},
                "results": self.results,
                "properties": {"ignoredRules": self.ignored},
            }],
        }
