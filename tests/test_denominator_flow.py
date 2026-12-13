# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Verify zero-total suggestions through local calculations without evaluating source."""
import ast
import unittest
from textwrap import indent

from scorer.verify_denominators import inspect_denominators


def sites(body, params="rows, other", prefix=""):
    tree = ast.parse(f"{prefix}def rate({params}):\n" + indent(body, "    "))
    return [n.lineno for n in inspect_denominators(tree)]


class DenominatorFlow(unittest.TestCase):
    def test_mean_and_weighted_rates_reference_the_same_input(self):
        for expr in ("sum(rows) / len(rows)", "rows.count(other) / len(rows)",
                     "sum(r.price * r.qty for r in rows) / sum(r.qty for r in rows)",
                     "round(sum(r.valid for r in rows) * 100 / len(rows), 1)",
                     "sum([r.cost for r in rows]) // len(rows)", "100 * other / sum(rows)",
                     "sum(rows) / rows.count(1)"):
            with self.subTest(expr=expr):
                self.assertEqual(sites("return " + expr), [2])

    def test_alias_chain_and_filtered_results_keep_the_division_line(self):
        body = ('"Share of active entries."\n'
                'selected = [r for r in rows if r.active]\n'
                'size: int = len(selected)\n'
                'eligible = selected\n'
                'hits = sum(r.valid for r in eligible)\n'
                'ratio = (\n'
                '    hits / size\n'
                ')\n'
                'return round(ratio * 100)')
        self.assertEqual(sites(body), [8])
        self.assertEqual(sites('count = rows.count("bad")\nshare = count / len(rows)\nreturn share'), [3])
        self.assertEqual(sites("n = len(rows)\ncopy = n\nreturn other * 100 / copy"), [4])
        self.assertEqual(sites("limit = rows\nreturn other * 100 / limit"), [3])
        self.assertEqual(sites("start = rows\ntotal = start + other\nreturn 100 * rows / total"), [4])
        self.assertEqual(sites("width = hi - lo\nreturn (x - lo) / width * 100", "x, lo, hi"), [3])

    def test_only_one_suggestion_when_the_direct_match_also_applies(self):
        for expr in ("rows * 100 // other", "rows * 100 / len(other)", "rows * 100 / (rows + other)"):
            with self.subTest(expr=expr):
                self.assertEqual(sites(f"return {expr}"), [2])

    def test_skip_fixed_length_except_after_filtering(self):
        params = "rows: tuple[int, int]"
        for prefix in ("copy = rows", "copy = [x * 2 for x in rows]"):
            self.assertEqual(sites(prefix + "\nreturn sum(copy) / len(copy)", params), [])
        self.assertEqual(sites("copy = [x for x in rows if x]\nreturn sum(copy) / len(copy)", params), [3])

    def test_omit_guards_escapes_and_invalidated_copies(self):
        for stmt in ("if not rows: return 0", "if not n: return None", "assert n > 0",
                     "if not n: n = 1", "m = n\nif not m: raise ValueError", "rows.append(1)",
                     "check(rows)", "n = max(n, 1)", "n += 1", "x = validate(n)", "obj.total = n",
                     "a, b = rows", "rows = [other]", "limit: int"):
            with self.subTest(stmt=stmt):
                self.assertEqual(sites(f"n = len(rows)\n{stmt}\nreturn sum(rows) / n"), [])
        for expr in ("sum(rows) / len(rows) if rows else 0", "rows and sum(rows) / len(rows)",
                     "sum(rows) / (len(rows) or 1)", "sum(rows) / max(len(rows), 1)",
                     "lambda: sum(rows) / len(rows)"):
            self.assertEqual(sites("return " + expr), [])

    def test_no_assumption_about_unrelated_quantities_or_calls(self):
        for expr in ("sum(rows) / len(other)", "sum(rows) / sum(other)", "other / sum(rows)",
                     "other / len(rows)", "len(other) / len(rows)", "other * 100 / (rows + 1)",
                     "rows * 100 / (rows - other)", "other * 100 / (rows + rows)",
                     "sum(rows, 5) / len(rows)", "sum(f(x) for x in rows) / len(rows)",
                     "sum(x for group in rows for x in group) / len(rows)",
                     "sum(x for x in other) / len(rows)", "other.items.count(1) / len(other.items)",
                     "rows.count(other.value) / len(rows)", "rows.count(other) / len(items)",
                     "sum([]) / len(rows)", "sum(rows) / len(rows + other)"):
            with self.subTest(expr=expr):
                self.assertEqual(sites("return " + expr), [])
        self.assertEqual(sites("data = [x for x in unknown]\nreturn sum(data) / len(data)"), [])
        self.assertEqual(sites("data = [x for x in rows if ok(x)]\nreturn sum(data) / len(data)"), [])

    def test_ambiguous_builtins_and_rounding(self):
        for prefix in ("from helper import *\n", "len = safe_size\n", "sum = bounded_sum\n"):
            self.assertEqual(sites("return sum(rows) / len(rows)", prefix=prefix), [])
        self.assertEqual(sites("return sum(rows) / len(rows)", "rows, sum"), [])
        body = "ok = other > 0\nif not ok: return 0\nreturn round(rows * 100 / other, 2)"
        self.assertEqual(sites(body), [])
        self.assertEqual(sites(body, "rows, other, round"), [4])
        self.assertEqual(sites(body.replace("rows * 100", "rows.value * 100").replace(", 2)", ", f())")), [4])

    def test_numeric_rates_and_partial_guards(self):
        for params in ("work: int, n: int", "work: float, n: int"):
            self.assertEqual(sites("return work / n", params), [2])
            self.assertEqual(sites("if work == 0: return 0\nreturn work // n", params), [3])
            for guard in ("n is None", "n < 0", "n > 0"):
                self.assertEqual(sites(f"if {guard}: raise ValueError\nreturn work / n", params), [3])
            for guard in ("n == 0", "n <= 0", "not n", "n is None or n < 1", "work == 0 or n == 0"):
                self.assertEqual(sites(f"if {guard}: return 0\nreturn work / n", params), [])
            self.assertEqual(sites("alias = n\nif alias == 0: return 0\nreturn work / n", params), [])
            for prefix in ("int = Count\n", "from module import *\n"):
                self.assertEqual(sites("return work / n", params, prefix), [])
        for params in ("work, n", "work: float, n", "work: int, n: float", "work: Vector, n: int"):
            self.assertEqual(sites("return work / n", params), [])

    def test_shared_baselines_and_paired_factors(self):
        for body in ("return (x - low) / (high - low)", "delta = x - low\nreturn delta / low",
                     "span = high - low\nif span < 0: return None\nreturn x / span",
                     "return low * high / (high + low)", "total = high + low\nreturn 2 * low * high / total"):
            with self.subTest(body=body):
                self.assertEqual(sites(body, "x, low, high"), [len(body.splitlines()) + 1])
        for expr in ("(x - low) / high", "(x - low) / (low - high)",
                     "2 * low * x / (high + low)", "x / (high + low)"):
            self.assertEqual(sites("return " + expr, "x, low, high"), [])
        self.assertEqual(sites("if high == low: return 0\nreturn (x - low) / (high - low)", "x, low, high"), [])

    def test_weighted_loop_requires_two_zero_initializers_and_no_writes_or_escape(self):
        body = "a = b = 0\nfor x, y in rows:\n    a += x * y\n    b += y\nreturn round(a / b, 2)"
        self.assertEqual(sites(body), [6])
        self.assertEqual(sites("a = 0\nb = 0.0\nfor x in rows:\n    a += x\n    b += 1\nreturn a // b"), [7])
        for bad in (body.replace("b = 0", "b = 1"), body.replace("x * y", "transform(x)"),
                    body.replace("x * y", "other"), body.replace("x, y", "rows, y"),
                    body.replace("in rows", "in rows or [(1, 1)]"), body.replace("b += y", "b = 1"),
                    body.replace("b += y", "a += y"), body.replace("return", "if not b: return 0\nreturn"),
                    body.replace("return", "else: b += 1\nreturn"), body.replace("a / b", "a / b if b else 0")):
            with self.subTest(body=bad):
                self.assertEqual(sites(bad), [])

    def test_mapping_shares_require_the_same_mapping_and_unconditional_iteration(self):
        body = "s = sum(rows.values())\nreturn {k: v / s for k, v in rows.items()}"
        self.assertEqual(sites(body), [3])
        for bad in (body.replace("in rows", "in other"), body.replace("items()", "items() if s"),
                    body.replace("items()", "items() for x in other"), body.replace("k, v", "s, v"),
                    body.replace("k: v", "k: k"), body.replace("v / s", "v / s if s else 0"),
                    body.replace("s = sum", "s = max"), body.replace("return", "if not s: return {}\nreturn")):
            with self.subTest(body=bad):
                self.assertEqual(sites(bad), [])

    def test_empty_substring_count_and_tuple_sum_have_different_zero_cases(self):
        self.assertEqual(sites('return 100 * other / rows.count("")', "rows: str, other"), [])
        self.assertEqual(sites('return 100 * other / rows.count(b"")', "rows: bytes, other"), [])
        self.assertEqual(sites("return 100 * other / sum(rows)", "rows: tuple[int, int], other"), [2])
