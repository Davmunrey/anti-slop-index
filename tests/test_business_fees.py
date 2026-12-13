# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Check tiered fees and integer rounding without loading any JavaScript."""
import unittest
from pathlib import Path

from scorer import business, case_replay
from scorer.business_js import predict


class FeeContracts(unittest.TestCase):
    def test_fee_example_and_controls_in_js_and_ts(self):
        path = Path(__file__).resolve().parents[1] / "examples/pr-review/fee-rounding.json"
        pair, result = case_replay.replay(path)
        self.assertEqual(result["status"], "matched")
        self.assertEqual(result["original"]["findings"][0]["line"], 4)
        inputs = [(1049, False, 10), (1050, False, 11), (1100, False, 11), (1050, True, 0),
                  (-1050, False, 0), (0, False, 0), (40000, False, 300)]
        for ext in ("js", "ts"):
            cases = [(i, {"file": f"fees.{ext}", "function": "fee", "args": [amount, waived], "expected": charge})
                     for i, (amount, waived, charge) in enumerate(inputs, 1)]
            for version in ("original", "corrected"):
                code = pair[version]
                if ext == "js":
                    code = code.replace(": number", "").replace(": boolean", "")
                with self.subTest(ext=ext, version=version):
                    report = {"status": "passed", "findings": []}
                    outcomes = business.apply(report, code.encode(), cases)
                    self.assertEqual(report["examples_checked"], len(inputs))
                    expected = [2] if version == "original" else []
                    self.assertEqual([i for i, value in outcomes.items() if value != "match"], expected)
                    self.assertEqual([(f["rule"], f["case"]) for f in report["findings"]],
                                     [("LOGIC001", i) for i in expected])

    def test_rounding_ties_and_numeric_operations(self):
        for expression, expected in (
                ("Math.round(0.5)", 1), ("Math.round(0.49999999999999994)", 0),
                ("Math.round(-0.5)", 0), ("Math.round(-0.5000000000000001)", -1),
                ("Math.round(-1.5)", -1), ("Math.round(-1.51)", -2),
                ("Math.round(4503599627370497)", 4503599627370497),
                ("Math.ceil(-1.9)", -1), ("Math.floor(-1.9)", -2),
                ("Math.trunc(-1.9)", -1), ("Math.abs(-1.5)", 1.5),
                ("Math.max(0, Math.min(300, 450), 10)", 300), ("Math.min(-3,)", -3),
                ("Math /* fee */ . round(7 / 2)", 4),
                ("true ? 0 : Math.round(1 / 0)", 0)):
            with self.subTest(expression=expression):
                self.assertEqual(predict("const f = () => " + expression, "f", [])[0], expected)

    def test_else_parses_all_branches_and_evaluates_only_the_first_match(self):
        source = ("const f = n => {\n"
                  "  if (n === 0) { return 0 }\n"
                  "  else if (n < 0) return -1\n"
                  "  else return charge(n)\n"
                  "}\n"
                  "function charge(n) { return Math.ceil(5 / n) }")
        for value, expected in [(0, (0, 2, 25)), (-2, (-1, 3, 26)), (2, (3, 4, 15))]:
            self.assertEqual(predict(source, "f", [value]), expected)
        self.assertEqual(predict(source.replace("else if", "if"), "f", [2])[0], 3)
        self.assertEqual(predict(source.replace("else return", "return"), "f", [-1])[0], -1)
        self.assertEqual(predict("const f = n => {if (n === 0) return 0; else return 1 / n}", "f", [0])[0], 0)
        for tail in ("else", "else {}", "else {return\n1;}", "else {return 1; return 2;}",
                     "else {return 1;} return 2;", "else {if (true) return 1;}"):
            with self.subTest(tail=tail), self.assertRaises(ValueError):
                predict("function f() { if (true) return 1; " + tail + " }", "f", [])

    def test_unsupported_math_shadowing_and_budgets_are_incomplete(self):
        for source in (
            "const f = Math => Math.round(3)",
            "const f = n => Math.ceil(n); function Math(n) {return n}",
            "const Math = n => n; const f = n => true || Math.round(n)",
            "const f = n => Math.round(true)",
            "const f = n => Math.max(n, false)",
            "const f = n => Math.min()",
            "const f = n => true ? n : Math.ceil(n, 2)",
            "const f = n => true || Math.privateName(n)",
            "const f = n => Math.round.call(n)",
            "const f = n => Math.round",
            "const f = n => Object.round(n)",
            "const f = n => Math.min(" + ",".join(["n"] * 33) + ")",
            "const f = n => " + "+".join(["Math.round(n)"] * 33),
            "const f = n => Math.round(" + "Math.ceil(" * 32 + "n" + ")" * 33,
            "function f(n) {" + "if (true) return 1; else " * 33 + "return n;}",
        ):
            with self.subTest(source=source), self.assertRaises(ValueError) as error:
                predict(source, "f", [1])
            self.assertNotIn("privateName", str(error.exception))
