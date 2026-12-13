# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Review a CRM export limit in two languages without loading the target module."""
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from scorer import business, case_replay
from scorer.business_js import predict


def variants(typed):
    params = "(rows: number, pro: boolean): boolean" if typed else "(rows, pro)"
    helper_params = "(n: number): boolean" if typed else "(n)"
    arrow = f"export const canExport = {params} => "
    helper = f"const withinLimit = {helper_params} => n < 100;\n"
    yield arrow + "pro ? true : rows < 100;"
    yield arrow + "pro || rows < 100;"
    yield f"export function canExport{params} {{ if (pro) return true; return rows < 100; }}"
    yield helper + arrow + "pro ? true : withinLimit(rows);"
    yield helper + arrow + "pro || withinLimit(rows);"
    yield arrow + "pro || (rows >= 0 && rows < 100);"


class ContactLimit(unittest.TestCase):
    def test_suspension_overrides_plan_and_export_limit(self):
        path = Path(__file__).resolve().parents[1] / "examples/pr-review/suspended-export.json"
        pair, result = case_replay.replay(path)
        self.assertEqual(result["status"], "matched")
        self.assertEqual(result["original"]["findings"][0]["line"], 2)
        for rows in (99, 100, 101):
            for pro in (False, True):
                for active in (False, True):
                    args = [rows, pro, active]
                    expected = active and (pro or rows <= 100)
                    with self.subTest(args=args):
                        before = predict(pair["original"], "canExport", args)
                        after = predict(pair["corrected"], "canExport", args)
                        self.assertIs(before[0], pro or expected)
                        self.assertIs(after[0], expected)
                        self.assertEqual(after[1], 2 if not active else 3 if pro else 4)

    def test_negation_binds_before_binary_operators_and_preserves_strict_inequality(self):
        for expression, expected in (
            ("!0", True), ("!!-0", False), ("!(-0.5)", False), ("!!x", True),
            ("!true && false", False), ("!false || false", True), ("!x !== true", True),
            ("!(x !== 2)", True), ("!x ? 1 : 2", 2), ("true || !(1 / 0)", True),
        ):
            with self.subTest(expression=expression):
                value = predict("const f = x => " + expression, "f", [2], typed=False)[0]
                self.assertIs(type(value), type(expected))
                self.assertEqual(value, expected)

    def test_skipped_guards_parse_without_running_and_keep_the_first_return(self):
        source = ("function f(x) {\n  if (!x) { return 0 }\n"
                  "  if (1 / x > 0) return 7;\n  return -1;\n}")
        self.assertEqual(predict(source, "f", [0]), (0, 2, 20))
        self.assertEqual(predict(source, "f", [2]), (7, 3, 25))
        self.assertEqual(predict(source, "f", [-1]), (-1, 4, 10))
        for expr in ("x != 1", "x!", "!", "!privateFn(x)", "x = 0", "!" * 33 + "x"):
            with self.subTest(expr=expr), self.assertRaises(ValueError) as error:
                predict(source.replace("1 / x > 0", expr), "f", [0])
            self.assertNotIn("privateFn", str(error.exception))
        chain = "const f = x => { " + "if (!x) return true; " * 32
        self.assertIs(predict(chain + "return false; }", "f", [1])[0], False)
        for tail in ("if (x > 0) return true; return false; }", "}"):
            with self.assertRaises(ValueError):
                predict(chain + tail, "f", [0])

    def test_only_the_free_plan_at_exactly_100_fails(self):
        for path in ("contacts.js", "contacts.ts"):
            cases = [{"file": path, "function": "canExport", "args": [rows, pro], "expected": expected}
                     for rows, pro, expected in [(99, False, True), (100, False, True), (101, False, False),
                                                 (99, True, True), (100, True, True), (101, True, True)]]
            contract = business.parse(json.dumps({"version": 1, "cases": cases}).encode())[path]
            for source in variants(path.endswith(".ts")):
                for comparison in ("<", "<="):
                    with self.subTest(path=path, code=source, op=comparison):
                        text = source.replace("< 100", comparison + " 100")
                        report = {"status": "passed", "findings": []}
                        with patch("subprocess.Popen", side_effect=AssertionError), \
                                patch("socket.socket", side_effect=AssertionError):
                            results = business.apply(report, text.encode(), contract)
                        self.assertEqual(report["examples_checked"], 6)
                        self.assertEqual([i for i, status in results.items() if status != "match"],
                                         [2] if comparison == "<" else [])
                        hits = [(f["rule"], f["case"]) for f in report["findings"]]
                        self.assertEqual(hits, [("LOGIC001", 2)] if comparison == "<" else [])

    def test_guard_returns_selected_expression_location_and_skips_arithmetic(self):
        source = ("export function allowed(rows: number, pro: boolean): boolean {\r\n"
                  "  if (pro) return true\n"
                  "  return 100 / rows >= 1;\n}")
        self.assertEqual(predict(source, "allowed", [0, True]), (True, 2, 19))
        self.assertEqual(predict(source, "allowed", [101, False]), (False, 3, 10))
        with self.assertRaises(ValueError):
            predict(source, "allowed", [0, False])
        with self.assertRaises(ValueError):
            predict(source, "allowed", [100, True], typed=False)
        arrow = "const f = (x, y) => { if (x > 0 && y) { return 1 / x } return 0 }"
        self.assertEqual(predict(arrow, "f", [0, True])[0], 0)
        self.assertEqual(predict(arrow, "f", [2, True])[0], 0.5)

    def test_logical_operators_return_operands_and_bind_above_conditional(self):
        for expression, expected in [
            ("true || false && false", True), ("false && true || 17", 17),
            ("true || false ? 10 : 20", 10), ("false || 2 + 3 === 5 && 3 < 4", True),
            ("false && 1 / 0", False), ("0 && 1 / 0", 0), ("-1 || 1 / 0", -1),
            ("0 || -1 && 0.5", 0.5), ("(1 || 3) + 2", 3), ("true && 4 || 3", 4),
            ("false || true || 1 / 0", True), ("true ? 0 : true && 1 / 0", 0),
        ]:
            with self.subTest(expression=expression):
                value = predict("const f = () => " + expression, "f", [], typed=False)[0]
                self.assertIs(type(value), type(expected))
                self.assertEqual(value, expected)

    def test_direct_helpers_have_their_own_scope(self):
        # The helper appears after its caller and reuses the caller's parameter name.
        source = ("export const total = x => double(x + 1) + x + double(x)\n"
                  "function double(x) { return x * 2 }")
        self.assertEqual(predict(source, "total", [3], typed=False)[0], 17)
        guarded = ("function canExport(n, pro) { if (pro) { return true; } return withinLimit(n, 100); }\n"
                   "const withinLimit = (n, limit) => n <= limit;")
        self.assertIs(predict(guarded, "canExport", [100, False])[0], True)
        self.assertIs(predict(guarded, "canExport", [101, False])[0], False)
        reciprocal = ("function ratio(x: number): number { return 10 / x; }\n"
                      "export const f = (x: number) => x === 0 || ratio(x) > 2;")
        self.assertIs(predict(reciprocal, "f", [0])[0], True)
        self.assertIs(predict(reciprocal, "f", [6])[0], False)
        self.assertEqual(predict("const value=()=>7; function f(){return value()}", "f", [])[0], 7)

    def test_guards_require_a_complete_unambiguous_block(self):
        for source in (
            "function f x {return x}", "function f(x) x", "function f(x) => x",
            "function f(x) { if (x) return true; return false; }",
            "function f(x) { if (true) return 1; }",
            "function f(x) { if (true) return true return false; }",
            "function f(x) { if (true) return true; return /*\n*/ false; }",
            "function f(x) { if (false) { return\n true; } return false; }",
            "function f(x) { if (true) { x++; return 0; } return 1; }",
            "function f(x) { if (false) return x; return x; return x; }",
            "function f(x) { return x; } const f = n => n;",
            "const f = n => n function g() { return 1 }",
            "function f(x) { return true ||; }", "function f(x) { return false && (1 + ); }",
            "function f(x) { return true && 1 / 0; }", "const f = x => false || 1 / 0",
        ):
            with self.subTest(source=source), self.assertRaises(ValueError):
                predict(source, "f", [1])

    def test_no_shadowed_dynamic_recursive_or_unbounded_calls(self):
        for source in (
            "const g = n => n; const f = g => g(1);",
            "function g(n) { return n; } function f(g) { return true || g(1); }",
            "const g = n => x; const f = x => g(x);",
            "const g = x => x; const f = n => g(n); const g = x => x;",
            "const g = x => x; const f = n => g(n); g = x => 1;",
            "const g = x => x; const f = n => true || g();",
            "const g = (x: boolean) => x; const f = n => g(n);",
            "function g(n): boolean {return n;} const f = n => g(n);",
            "const f = x => true || privateFn(x);",
            "const f = x => true || f(x);",
            "const g = x => f(x); const f = x => g(x);",
            "const g = x => x; const h = x => g(x); const f = x => h(x);",
            "const f = x => { function g() { return 1; } return g(); }",
            "const f = x => (g)(x); const g = x => x;",
            "const f = x => g.x(x);", "const f = x => g(...x);", "const f = x => eval(x);",
            "const g = n => n; const f = n => g(" + ",".join(["n"] * 33) + ");",
            "const g = n => n; const f = n => " + "+".join(["g(n)"] * 33) + ";",
        ):
            with self.subTest(source=source), self.assertRaises(ValueError) as error:
                predict(source, "f", [1])
            self.assertNotIn("private", str(error.exception))
