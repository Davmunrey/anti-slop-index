# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Verify compound integer guards and the limits of the proof."""
import json
import os
import unittest
from itertools import product

from scorer import verify
from scorer.verify_ranges import _classify


class JointStates(unittest.TestCase):
    def test_threshold_partition_matches_independent_integer_grid(self):
        seen = set()
        for (a, b, c), join in product(product(range(-2, 3), repeat=3), ("&&", "||")):
            program = [("x", "<", a), ("y", "==", b), "||",
                       ("x", "<", c), ("y", "==", b), "||", "!", join]
            combine = all if join == "&&" else any
            answers = {combine([x < a or y == b, x >= c and y != b])
                       for x, y in product(range(-6, 7), repeat=2)}
            observed = _classify(program)
            self.assertIs(observed, answers.pop() if len(answers) == 1 else None)
            seen.add(observed)
        self.assertEqual(seen, {None, True, False})

    def test_no_proof_from_partial_state_space(self):
        program = [("a", ">", 0), ("a", "<=", 0), "||"]
        for name in "bcde":
            program.extend([(name, "==", 1), "||"])
        self.assertIs(_classify(program), True)  # 3 ** 5 states
        self.assertIsNone(_classify(program + [("f", "==", 1), "||"]))


_TEMPLATES = {
    "java": "class Shop { boolean allow(int qty, long age) {\n  if (GUARD) return true;\n  return false; } }",
    "cs": "class Shop { bool Allow(int qty, long age) {\n  if (GUARD) return true;\n  return false; } }",
    "go": "package shop\nfunc allow(qty int, age int64) bool {\n  if GUARD { return true }\n  return false\n}",
    "rs": "fn allow(qty: i32, age: i64) -> bool {\n  if GUARD { return true; }\n  false\n}",
    "php": "<?php function allow(int $qty, int $age): bool {\n  if (GUARD) return true;\n  return false; }",
}


def _review(suffix, guard):
    if suffix == "php":
        guard = guard.replace("qty", "$qty").replace("age", "$age")
    code = _TEMPLATES[suffix].replace("GUARD", guard)
    report = verify.review_bytes("shop." + suffix, code.encode())
    if not any("integer guards" in check for check in report.get("checks", [])):
        raise AssertionError(report)
    return report["findings"], code


if os.environ.get("ANTI_SLOP_AST") == "1":
    class CompoundGuards(unittest.TestCase):
        def test_nested_negated_and_joint_conditions_across_languages(self):
            cases = (
                ("qty >= 2 && qty <= 2 && qty != 2", "RANGE001", "&&",
                 "qty >= 2 && qty <= 3 && qty != 2"),
                ("qty < 1 || (qty >= 1 && qty < 8) || 8 <= qty", "RANGE002", "||",
                 "qty < 1 || (qty >= 1 && qty < 8) || 8 < qty"),
                ("!(qty < -1 || qty >= -1)", "RANGE001", "!",
                 "!(qty < -1 || qty > -1)"),
                ("(qty < 2 || age == 10) && (qty >= 2 && age != 10)", "RANGE001", "&&",
                 "(qty < 2 || age == 10) && (qty >= 2 && age != 11)"),
                ("(qty < 2 && age < 3) || !(qty < 2 && age < 3)", "RANGE002", "||",
                 "(qty < 2 && age < 3) || !(qty < 2 && age < 4)"),
            )
            for suffix, (bad, rule, outer, fixed) in product(_TEMPLATES, cases):
                with self.subTest(suffix=suffix, bad=bad):
                    issues, code = _review(suffix, bad)
                    finding, = issues
                    self.assertEqual(finding["rule"], rule)
                    line = 3 if suffix == "go" else 2
                    text = code.splitlines()[line - 1]
                    column = text.index(outer) if bad.startswith("(") else text.rindex(outer)
                    self.assertEqual((finding["line"], finding["column"]), (line, column + 1))
                    self.assertNotIn("qty", json.dumps(finding))
                    self.assertEqual(_review(suffix, fixed)[0], [])

        def test_unknown_terms_are_never_removed_from_a_proof(self):
            for suffix in _TEMPLATES:
                for guard in ("(qty < 0 && qty >= 0) || entitled(age)",
                              "(qty < 0 && qty >= 0) || qty < age",
                              "qty < 2 || (qty >= 2 && age > 5)",
                              "qty > 9 || qty < 8 || age == 0",
                              "qty < 0 || (qty >= 0 && age + 1 < 4)"):
                    with self.subTest(suffix=suffix, guard=guard):
                        self.assertEqual(_review(suffix, guard)[0], [])

        def test_ambiguous_parentheses_and_unsupported_operators_abstain(self):
            self.assertEqual(_review("java", "qty < 0 && (/* unknown */ qty >= 0)")[0], [])
            self.assertEqual(_review("java", "(qty < 0) ^ (qty >= 0)")[0], [])

        def test_oversized_conditions_are_skipped_whole(self):
            always = "(qty <= 0 || qty > 0)"
            self.assertEqual(len(_review("java", "!" * 61 + always)[0]), 1)
            self.assertEqual(_review("java", "!" * 62 + always)[0], [])
            self.assertEqual(_review("java", "!" * 100 + always)[0], [])
            self.assertEqual(_review("java", " || ".join([always] * 24))[0], [])
