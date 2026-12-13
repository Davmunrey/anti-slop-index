# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Review JS and TS contracts with block-local constants, without a JS runtime."""
import json
import unittest
from unittest.mock import patch

from scorer import business
from scorer.business_js import predict


class LocalFlow(unittest.TestCase):
    def test_usage_after_credits_checks_only_the_missing_boundary(self):
        source = """export function charge(units: number, credit: number, waived: boolean): number {
  const net: number = Math.max(0, units - credit)
  if (waived) return 0
  const included: boolean = net < 100
  if (included) return 0
  const extra = net - 100, cents = extra * 30
  return Math.max(50, cents)
}"""
        orders = [(119, False, 0), (120, False, 0), (121, False, 50), (122, False, 60), (122, True, 0)]
        for path in ("billing.ts", "billing.js"):
            module = source if path.endswith(".ts") else source.replace(": number", "").replace(": boolean", "")
            cases = [{"file": path, "function": "charge", "args": [units, 20, waived], "expected": expected}
                     for units, waived, expected in orders]
            contract = business.parse(json.dumps({"version": 1, "cases": cases}).encode())[path]
            for operator, hits in [("<", [("LOGIC001", 2, 7, 10)]), ("<=", [])]:
                code = module.replace("< 100", operator + " 100")
                report = {"status": "passed", "findings": []}
                with self.subTest(path=path, operator=operator), patch("subprocess.Popen", side_effect=AssertionError):
                    business.apply(report, code.encode(), contract)
                    self.assertEqual(report["examples_checked"], len(orders))
                    self.assertEqual([(i["rule"], i["case"], i["line"], i["column"]) for i in report["findings"]],
                                     hits)

    def test_helpers_get_fresh_locals_and_block_names_do_not_leak(self):
        source = """const quote = (n: number): number => {
  const units = n + 1
  if (units < 1) {
    const price = rate(-units)
    return -price
  } else if (units === 1) return 0
  else {
    const price = rate(units)
    return price + units
  }
}
function rate(n: number) {
  const units: number = n * 2, total = units + 1
  return total
}"""
        for n, outcome in [(-3, (-5, 5, 12)), (0, (0, 6, 34)), (2, (10, 9, 12))]:
            self.assertEqual(predict(source, "quote", [n]), outcome)
        self.assertEqual(predict(source, "rate", [8])[0], 17)

    def test_fallthrough_is_lazy_and_initializers_match_js_line_breaks(self):
        source = """const f = n => {
  const empty = !n /* a
    newline */
  if (empty) return 0
  const price = 100
    / n
  return price
}"""
        self.assertEqual(predict(source, "f", [0]), (0, 4, 21))
        self.assertEqual(predict(source, "f", [4]), (25, 7, 10))
        with self.assertRaises(ValueError):
            predict(source.replace("100", "privateFn(100)"), "f", [0])
        with self.assertRaises(ValueError):
            predict(source.replace("!n", "false"), "f", [0])

    def test_reject_ambiguous_names_invalid_declarations_and_wrong_types(self):
        for body in (
            "const x = 1; return x;", "const y = x, y = 2; return y;",
            "const y = y; return y;", "const y = z; const z = x; return y;",
            "const y: number = true; return y;", "const y: boolean = x; return y;",
            "const y = x return y;", "const y; return x;", "const {a} = x; return a;",
            "if (!x) const y = 2; return x;", "if (!x) return 0; else const y = 2; return y;",
            "if (!x) {const y = 2; return y;} return y;",
            "const y = x; if (!x) {const y = 2; return y;} return y;",
            "const Math = x; return Math.round(x);", "const y = Math.ceil(x); const Math = 1; return y;",
            "if (x > 0) return cost(x); const cost = x; return cost;",
            "const cost = cost(x); return cost;", "const y = x; return y();",
            "const y = x; return y++;", "const y = unknown(x); return x;",
        ):
            with self.subTest(body=body), self.assertRaises(ValueError):
                predict("function cost(x) {return x;} const f = x => {" + body + "}", "f", [1])
        with self.assertRaises(ValueError):
            predict("const f = x => {const y: number = x; return y;}", "f", [1], typed=False)

    def test_binding_budget_covers_skipped_blocks_and_multi_declarations(self):
        bindings = ", ".join(f"v{i} = x" for i in range(32))
        source = "const f = x => { if (!x) return 0; const " + bindings + "; return v31; }"
        self.assertEqual(predict(source, "f", [4])[0], 4)
        with self.assertRaises(ValueError):
            predict(source.replace("return 0;", "{ const another = 0; return another; }"), "f", [0])
