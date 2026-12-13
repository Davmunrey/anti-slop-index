# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Business guards with a known answer and adjacent controls across five parsers."""
import json
import operator
import os
import unittest
from itertools import product

from scorer import pr_comment, verify
from scorer.verify_ranges import constant
from scorer.verify_types import inspect_types

# Small source fixtures only. Feed text to the parser, never to the target runtime.
EXAMPLES = {
    "java": "class Shop { boolean allow(int count) {\n  if (GUARD) return true;\n  return false; } }",
    "cs": "class Shop { bool Allow(int count) {\n  if (GUARD) return true;\n  return false; } }",
    "go": "package shop\nfunc allow(count int) bool {\n  if GUARD { return true }\n  return false\n}",
    "rs": "fn allow(count: i32) -> bool {\n  if GUARD { return true; }\n  false\n}",
    "php": "<?php function allow(int $count): bool {\n  if (GUARD) return true;\n  return false; }",
}


def source(suffix, guard):
    return EXAMPLES[suffix].replace("GUARD", guard.replace("count", "$count") if suffix == "php" else guard)


class Scope(unittest.TestCase):
    def test_integer_transitions_against_exhaustive_small_intervals(self):
        comparisons = {"<": operator.lt, ">": operator.gt, "<=": operator.le, ">=": operator.ge,
                       "==": operator.eq, "!=": operator.ne}
        predicates = list(product(comparisons, range(-2, 3)))
        for (op_a, a), join, (op_b, b) in product(predicates, ("&&", "||"), predicates):
            aggregate = all if join == "&&" else any
            expected = {aggregate([comparisons[op_a](x, a), comparisons[op_b](x, b)]) for x in range(-10, 11)}
            self.assertIs(constant((op_a, a), join, (op_b, b)), expected.pop() if len(expected) == 1 else None)

    def test_parser_is_optional_and_lexical_checks_remain_available(self):
        from unittest.mock import patch
        with patch.dict(os.environ, ANTI_SLOP_AST=""):
            for suffix in EXAMPLES:
                report = verify.review_bytes("shop." + suffix, source(suffix, "count < 0 && count > 10").encode())
                self.assertEqual(report["findings"], [])
                self.assertNotIn("checks", report)
                self.assertIn("lexical checks", report["tool"])


if os.environ.get("ANTI_SLOP_AST") == "1":
    class ParsedGuards(unittest.TestCase):
        def test_each_language_rejects_an_empty_discount_band_and_an_unconditional_refund(self):
            for suffix in EXAMPLES:
                for guard, rule, control in (
                    ("count > -1 && count < 0", "RANGE001", "count >= -1 && count < 0"),
                    ("count > 99 && count < 100", "RANGE001", "count >= 99 && count < 100"),
                    ("0 <= count || count < 100", "RANGE002", "0 <= count && count < 100"),
                    ("count >= 7 && (7 > count)", "RANGE001", "count >= 7 && (7 >= count)"),
                    ("count == 0 || count != 0", "RANGE002", "count == 0 || count != 1"),
                ):
                    with self.subTest(suffix=suffix, guard=guard):
                        path = "shop." + suffix
                        code = source(suffix, guard).replace("\n", "\r\n")
                        report = verify.review_bytes(path, code.encode())
                        self.assertEqual(report["status"], "findings")
                        self.assertIn("integer guards", report["checks"][0])
                        issue, = report["findings"]
                        self.assertEqual(issue["rule"], rule)
                        row = 3 if suffix == "go" else 2
                        symbol = "&&" if "&&" in guard else "||"
                        self.assertEqual(issue["line"], row)
                        self.assertEqual(issue["column"], code.splitlines()[row - 1].index(symbol) + 1)
                        self.assertNotIn("count", json.dumps(issue))
                        self.assertNotIn("100", json.dumps(issue))
                        pr = {"sha": "b" * 40, "unscanned": 0, "files": [report], "removed": 0}
                        self.assertTrue(pr_comment.needs_review(pr))
                        self.assertIn(f"{path}#L{row}", pr_comment.render(pr, 9))
                        fixed = verify.review_bytes(path, source(suffix, control).encode())
                        self.assertEqual((fixed["status"], fixed["findings"]), ("passed", []))

        def test_reject_ambiguous_types_bindings_calls_and_mixed_logic(self):
            bad = "count > 9 && count < 3"
            for suffix in EXAMPLES:
                for guard in ("count > 9 && other < 3", "count > 9 && count < cap", "count > 9 || count < 3",
                              "get(count) > 9 && get(count) < 3", "count > 9 && count + 1 < 3",
                              "count > 9 && count < 3 || flag", "count > 9 && count < 3000000000",
                              "count > 9 && count < 3.5", "count > 9", "count > 9 && flag",
                              "count > 9 && 2 < 3", "count > count && count < 3"):
                    with self.subTest(suffix=suffix, guard=guard):
                        self.assertEqual(inspect_types("f." + suffix, source(suffix, guard))[1], [])
                code = source(suffix, bad)
                for text in (code.replace("int ", "double ").replace("count int)", "count float64)")
                             .replace(": i32", ": f64").replace("double $", "float $"),
                             code.replace("if ", "return false; if ")):
                    with self.subTest(suffix=suffix, text=text):
                        self.assertEqual(inspect_types("f." + suffix, text)[1], [])

        def test_do_not_assume_primitive_names_or_parameter_identity(self):
            guard = "count > 9 && count < 3"
            rust = source("rs", guard)
            go = source("go", guard)
            for suffix, code in (
                ("rs", "use crate::other::*;\n" + rust),
                ("java", r"//\u000a" + "\n" + source("java", guard)),
                ("java", "interface Shop { boolean allow(int count); }"),
                ("rs", "type i32 = f64;\n" + rust),
                ("rs", "use crate::other::Value as i32;\n" + rust),
                ("go", go.replace("func allow", "type int = float64\nfunc allow")),
                ("go", go.replace("if count", "if count := 0.1; count")),
                ("php", source("php", guard).replace("int $count", "int $count = null")),
                ("php", source("php", guard).replace("int $count", "int &$count")),
                ("cs", source("cs", guard).replace("int count", "ref int count")),
                ("java", source("java", guard).replace("int count", "Integer count")),
                ("java", source("java", guard).replace("if ", "// if (count < 0 && count > 1)\n if ")
                 .replace("count > 9", "count > 1")),
                ("cs", "class Shop { bool Allow(int count) { return true; } }"),
                ("cs", "class Shop { bool Allow(int count) { if (true) return true; return false; } }"),
                ("php", source("php", guard).replace("count < 3", "count < 03")),
                ("php", source("php", guard).replace("$count > 9", "$count >= 0x10")),
                ("java", source("java", guard).replace("count > 9", "count + 1 > 9")),
                ("go", go.replace("count int", "count, other int").replace("count < 3", "other < 3")),
                ("java", source("java", guard).replace("int count", "int count, int other")
                 .replace("count < 3", "other < 3")),
                ("php", "<?php function emptyBody(int $n) {}"),
            ):
                with self.subTest(code=code):
                    self.assertEqual(inspect_types("f." + suffix, code)[1], [])

        def test_a_comment_before_the_entry_guard_preserves_the_location(self):
            for suffix in EXAMPLES:
                with self.subTest(suffix=suffix):
                    code = source(suffix, "count > 9 && count < 3").replace("if ", "/* line */\n  if ")
                    issue, = inspect_types("f." + suffix, code)[1]
                    self.assertEqual(issue["line"], 4 if suffix == "go" else 3)

        def test_existing_literal_return_check_survives_a_guard_finding(self):
            code = source("java", "count > 3 && count < 0").replace("return true", "return 10")
            self.assertEqual({i["rule"] for i in inspect_types("shop.java", code)[1]}, {"RANGE001", "TYPE001"})
