# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Tests for the rule checks in scripts/validate.py."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scorer"))
import slop_score  # noqa: E402
import validate  # noqa: E402


def regex_rule(pattern, *examples):
    rule = {"id": "T001", "regex": pattern, "should_match": list(examples)}
    rule["_re"] = slop_score.compile_rule(rule)
    return rule


class Branches(unittest.TestCase):
    def test_split_ignores_bars_in_groups_classes_and_escapes(self):
        pattern = r"a(?:b|c)|[|x]|\||[]|]y|z"
        self.assertEqual(validate.regex_branches(pattern), ["a(?:b|c)", "[|x]", r"\|", "[]|]y", "z"])

    def test_every_alternative_needs_an_example(self):
        rule = regex_rule(r"\bdelve\b|\btapestry\b", "We delve in.")
        self.assertEqual(validate.untested_branches(rule, "words"), [r"\btapestry\b"])
        rule = regex_rule(r"\bdelve\b|\btapestry\b", "We delve in.", "A tapestry.")
        self.assertEqual(validate.untested_branches(rule, "words"), [])

    def test_back_references_keep_their_numbers(self):
        rule = regex_rule(r"(a)\1|(b)\2", "aa", "bb")
        self.assertEqual(validate.untested_branches(rule, "lines"), [])


if __name__ == "__main__":
    unittest.main()
