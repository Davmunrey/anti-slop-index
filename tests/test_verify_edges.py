# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Verify Python test suggestions from the checked blob to the PR comment."""
import ast
from contextlib import redirect_stdout
import io
import json
import unittest
from unittest.mock import patch

from scorer import pr_bot, pr_comment, verify, verify_edges


def scan(source):
    calls = verify.ReviewInputs()
    with patch.object(verify, "check_python", return_value=[]):
        item = verify.check_input("example.py", source.encode(), calls)
    calls.finish([item])
    return dict(sha="a" * 40, files=[item], removed=0, unscanned=0)


class BoundaryAdvice(unittest.TestCase):
    def test_suggestions_use_one_parse_and_do_not_block_a_review(self):
        source = ("def ratio(café, total): return café * 100 // total\r\n"
                  "def first(text): return text[0].isalpha()\n"
                  "def trim(n: int):\n"
                  "    while n and n % 3 == 0:\n"
                  "        n /= 3\n")
        with patch("ast.parse", wraps=ast.parse) as parse:
            review = scan(source)
        parse.assert_called_once()
        item, = review["files"]
        self.assertTrue(item["edge_checks"])
        self.assertEqual((item["status"], item["findings"]), ("passed", []))
        self.assertFalse(pr_comment.needs_review(review))
        self.assertEqual([(i["rule"], i["line"]) for i in item["advice"]],
                         [("PY-ZERO001", 1), ("PY-INDEX001", 2), ("PY-PRECISION001", 5)])
        self.assertEqual(item["advice"][0]["column"], source.index("café *") + 1)
        self.assertNotIn("caf", json.dumps(item))
        for text in (pr_comment.render(review, 8), "\n".join(pr_bot._summary_rows(review))):
            for part in ("Suggestions (non-blocking)", "PY-ZERO001", "example.py#L5", "Python boundaries"):
                self.assertIn(part, text)

    def test_bounds_and_parser_failures_never_look_like_a_full_review(self):
        source = "".join(f"def f{i}(a, b): return a * 100 / b\n" for i in range(12))
        review = scan(source)
        item, = review["files"]
        self.assertEqual(len(item["advice"]), 10)
        self.assertTrue(item["edge_checks_limited"])
        self.assertIn("Python boundary checks limited", pr_comment.render(review, 8, question="coverage"))
        with redirect_stdout(io.StringIO()) as out:
            verify.display(item)
        self.assertIn("Python boundary checks limited", out.getvalue())
        self.assertTrue(scan("def bad(")["files"][0]["edge_checks_limited"])
        with patch.object(verify_edges, "CHECKS", [(self.fail_analysis, "test", "", "", "")]):
            item, = scan("def f(): pass\nf(1)")["files"]
        self.assertTrue(item["edge_checks_limited"])
        self.assertNotIn("edge_checks", item)
        self.assertEqual(item["findings"][0]["rule"], "PY-CALL001")

    def test_limit_keeps_earliest_locations_including_class_methods(self):
        source = ("class Summary:\r    @staticmethod\r    def first(été): return été[0].isalpha()\r"
                  + "".join(f"def later{i}(text): return text[0].isdigit()\r" for i in range(12)))
        item, = scan(source)["files"]
        self.assertTrue(item["edge_checks_limited"])
        self.assertEqual([row["line"] for row in item["advice"]], list(range(3, 13)))
        self.assertEqual(item["advice"][0]["column"], source.split("\r")[2].index("été[") + 1)

    @staticmethod
    def fail_analysis(tree):
        raise RecursionError

    def test_safe_boundaries_produce_no_suggestions(self):
        source = ("def percentage(done, total): return 100 * done // total if total else 0\n"
                  "def first(text): return bool(text) and text[0].isdigit()\n"
                  "def reduce_factor(n: int):\n"
                  "    while n and n % 3 == 0: n //= 3\n")
        item, = scan(source)["files"]
        self.assertTrue(item["edge_checks"])
        self.assertNotIn("edge_checks_limited", item)
        self.assertNotIn("advice", item)
