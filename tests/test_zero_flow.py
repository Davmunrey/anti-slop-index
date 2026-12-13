# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Review derived zero denominators without evaluating submitted expressions."""
import ast
import unittest
from textwrap import indent

from scorer.verify_denominators import inspect_denominators


def sites(body, params="x, y, z", prefix=""):
    module = ast.parse(f"{prefix}def rate({params}):\n" + indent(body, "    "))
    return [item.lineno for item in inspect_denominators(module)]


class ZeroFlow(unittest.TestCase):
    def test_selected_rows_and_materialized_generators(self):
        for selected in ("[r['n'] for r in x if r.get('flag', False)]",
                         "list(k for k, v in x.items() if v)", "sorted(r for r in x.values() if r)"):
            body = f"kept = {selected}\ncopy = kept\nreturn sum(copy) / len(kept)"
            self.assertEqual(sites(body), [4])
            self.assertEqual(sites(body.replace("return sum", "if not copy: return 0\nreturn sum")), [])
        for bad in ("(v for v in x if v)", "[v for v in x if check(v)]",
                    "[r for r in x if r.get(y)]", "[v for v in x if (z := v)]",
                    "custom(v for v in x if v)"):
            self.assertEqual(sites(f"keep = {bad}\nreturn sum(keep) / len(keep)"), [])
        self.assertEqual(sites("keep = sorted(v for v in x if v)\nreturn sum(keep) / len(keep)", "x, sorted"), [])

    def test_scale_factors_and_conditional_guards(self):
        self.assertEqual(sites("delta = y - z\nreturn x * 3600 / delta"), [3])
        self.assertEqual(sites("total = sum(x.values())\nreturn {k: v * 20 / total for k, v in x.items()}"), [3])
        self.assertEqual(sites("if x < 0 or y < 0: return 0\nreturn x // y"), [3])
        self.assertEqual(sites("if x < 0 or y <= 0: return 0\nreturn x // y"), [])
        self.assertEqual(sites("if x < 0 or not y: return 0\nreturn x // y"), [])
        self.assertEqual(sites("if x < -5: return 0\nreturn (x - 3) % len(y)"), [3])
        self.assertEqual(sites("if x < -5 or not y: return 0\nreturn (x + 3) % len(y)"), [])
        self.assertEqual(sites("return x * 24 / y"), [])

    def test_intersection_member_and_pool_must_share_the_source(self):
        body = "a = {v for v in x if v.ok}\nb = {w for w in y if w.ok}\nreturn len(b & a) / len(a)"
        self.assertEqual(sites(body), [4])
        self.assertEqual(sites(body.replace("len(a)", "len(z)")), [])
        self.assertEqual(sites(body.replace("return len", "if not a: return 0\nreturn len")), [])
        self.assertEqual(sites("both = len(x & y)\nreturn both * 2 / (len(y) + len(x))"), [3])
        self.assertEqual(sites("both = len(x & y)\nreturn both * 2 / (len(z) + len(x))"), [])
        self.assertEqual(sites("if not x: return 0\nreturn len(x & y) / len(x)"), [])

    def test_nonempty_input_can_have_a_zero_mean_or_no_intervals(self):
        self.assertEqual(sites("if not x: return 0\naverage = sum(x) / len(x)\nreturn y / average"), [4])
        self.assertEqual(sites("if not x: return 0\nn = len(x) - 1\nreturn 1 / n"), [4])
        self.assertEqual(sites("if len(x) <= 1: return 0\nn = len(x) - 1\nreturn 1 / n"), [])
        self.assertEqual(sites("if not x: return 0\naverage = sum(x) / len(x)\nreturn y / (average or 1)"), [])

    def test_several_result_fields_and_tuple_binding(self):
        body = "a, b = x['a'], x['b']\nreturn {'a': a, 'ratio': a / b}"
        self.assertEqual(sites(body), [3])
        for bad in (body.replace("a / b", "a / b if b else 0"), body.replace("'a': a", "'a': validate(b)"),
                    body.replace("a, b =", "a, a ="), body.replace("a, b =", "a, b, c ="),
                    body.replace("x['b']", "a")):
            self.assertEqual(sites(bad), [])
        self.assertEqual(sites("return [x * 100 / y, x * 100 / z]"), [2, 2])

    def test_aliased_module_and_one_warning_per_divisor_per_line(self):
        body = "a, b = x[0] - y[0], x[1] - y[1]\nd = m.hypot(a, b)\nreturn a / d, b / d"
        prefix = "import math as m\n"
        self.assertEqual(sites(body, prefix=prefix), [5])
        self.assertEqual(sites(body.replace(", b / d", ", \\\n    b / d"), prefix=prefix), [5, 6])
        self.assertEqual(sites(body.replace("return a", "if not d: return None\nreturn a"), prefix=prefix), [])
        self.assertEqual(sites(body.replace("hypot(a, b)", "hypot(a, 2)"), prefix=prefix), [])
        self.assertEqual(sites(body, "m, x, y", prefix), [])
        self.assertEqual(sites(body, prefix="import other as m\n"), [])
