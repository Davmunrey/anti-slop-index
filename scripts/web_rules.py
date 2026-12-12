# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Compile the scorer's rule files for the offline review page.

This translates the subset of Python regex syntax in our rule files. Run
scripts/check_web_rules.py to compare both engines on every labeled example.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scorer"))
import slop_score  # noqa: E402

# JavaScript \w and \b are ASCII even in Unicode mode. Expand them so words
# such as «équipe» have the same edges in both engines.
_ALNUM = r"\p{L}\p{N}_"
_WORD = "[" + _ALNUM + "]"
_BOUNDARY = rf"(?:(?<!{_WORD})(?={_WORD})|(?<={_WORD})(?!{_WORD}))"
_SPACE = r"\p{White_Space}\x1c-\x1f"
_TOKEN = re.compile(r"\\U[0-9a-fA-F]{8}|\\.|[][]")


def browser_pattern(pattern: str, flags: str) -> str:
    """Return a RegExp constructor argument for the 'mu' flags."""
    # A scoped flag for month names (SV016) needs to work before ES2025.
    def fold_literals(match: re.Match) -> str:
        return "(?:" + "".join(c if c == "|" else f"[{c.lower()}{c.upper()}]"
                               for c in match[1]) + ")"

    if "i" in flags:
        pattern = re.sub("[İı]", "i", pattern)  # paired with viewInfo in score.js
    pattern = re.sub(r"\(\?i:([a-zA-Z|]+)\)", fold_literals, pattern)
    pattern = pattern.replace("(?P<", "(?<")
    pattern = re.sub(r"\(\?P=(\w+)\)", r"\\k<\1>", pattern)
    pattern = pattern.replace(r"[^\W\d_]", r"[\p{L}\p{Nl}\p{No}]")
    in_class = False

    def translate(match: re.Match) -> str:
        nonlocal in_class
        token = match[0]
        if token in ("[", "]"):
            in_class = token == "["
        elif token.startswith(r"\U"):
            return r"\u{" + token[2:] + "}"
        elif token == r"\w":
            return _ALNUM if in_class else _WORD
        elif token == r"\d":
            return r"\p{Nd}"
        elif token == r"\s":
            return _SPACE if in_class else "[" + _SPACE + "]"
        elif token == r"\S" and not in_class:
            return "[^" + _SPACE + "]"
        elif token == r"\b" and not in_class:
            return _BOUNDARY
        elif token == r"\A":
            return r"(?<![\s\S])"
        elif token == r'\"' or (token == r"\-" and not in_class):
            return token[1]  # identity escapes are invalid under the Unicode flag
        return token

    return _TOKEN.sub(translate, pattern)


def _rule(source: dict) -> dict:
    item = {key: source[key] for key in ("id", "title", "why", "sources", "weight", "allowance",
                                         "scope", "scored") if key in source}
    for key in ("should_match", "should_not_match"):
        item[key] = source[key][:1]
    flags = source.get("flags", "i")
    if set(flags) - {"i", "s"}:
        raise ValueError(f"{item['id']}: unsupported browser flags {flags}")
    item["flags"] = "gmu" + flags
    item["regex"] = browser_pattern(source["_re"].pattern, flags)
    if "ignore" in source:
        item["ignore"] = browser_pattern(source["ignore"], flags)
    return item


def bundle() -> dict:
    result = {}
    for domain in slop_score.available_domains():
        data = slop_score.load_rules(domain)
        result[domain] = {"unit": data.get("unit", "lines"),
                          "rules": [_rule(rule) for rule in data["rules"]]}
    return result
