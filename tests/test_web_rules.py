# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Tests for the rule catalog. scripts/check_web_rules.py tests the JS matches."""
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import web_rules  # noqa: E402
from web_rules import slop_score  # noqa: E402


class BrowserCatalog(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(json.dumps(web_rules.bundle()))

    def test_every_rule_keeps_its_labels_credit_and_scoring_metadata(self):
        self.assertEqual(sorted(self.data), slop_score.available_domains())
        for domain, packed in self.data.items():
            source = slop_score.load_rules(domain)
            self.assertEqual(packed["unit"], source.get("unit", "lines"))
            self.assertEqual(len(packed["rules"]), len(source["rules"]))
            for rule, original in zip(packed["rules"], source["rules"]):
                with self.subTest(domain=domain, rule=original["id"]):
                    for key in ("id", "title", "why", "sources", "weight", "allowance", "scored", "scope"):
                        self.assertEqual(rule.get(key), original.get(key), key)
                    for key in ("should_match", "should_not_match"):
                        self.assertEqual(rule[key], original[key][:1])
                    self.assertTrue(rule["regex"])
                    self.assertEqual("ignore" in rule, "ignore" in original)

    def test_unknown_flags_stop_the_build_instead_of_changing_a_rule(self):
        data = slop_score.load_rules("writing")
        data["rules"][0]["flags"] = "x"
        with patch.object(slop_score, "load_rules", return_value=data):
            with self.assertRaisesRegex(ValueError, "unsupported browser flags x"):
                web_rules.bundle()


if __name__ == "__main__":
    unittest.main()
