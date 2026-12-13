# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Boundary advice follows the divisor and respects guards on the derived value."""
import ast
import unittest
from textwrap import indent

from scorer.verify_denominators import inspect_denominators


def locations(body, params="x, y, z"):
    tree = ast.parse(f"def compute({params}):\n" + indent(body, "    "))
    return [node.lineno for node in inspect_denominators(tree)]


class FlowDenominators(unittest.TestCase):
    def test_normalizing_a_nonempty_collection_can_still_divide_by_zero(self):
        body = ("if not x: return []\nlow = min(x)\nhigh = max(x)\n"
                "scale = high - low\nreturn [(sample - low) / scale for sample in x]")
        self.assertEqual(locations(body), [6])
        for expr in ("[v / sum(x) for v in x]", "{v / max(x) for v in x}",
                     "[(v - min(x)) / (max(x) - min(x)) for v in x]"):
            self.assertEqual(locations("if not x: return []\nreturn " + expr), [3])
        for change in (body.replace("return [(", "if not scale: return []\nreturn [("),
                       body.replace("for sample in x", "for sample in y"),
                       body.replace("min(x)", "min(y)"), body.replace("sample - low", "sample - high"),
                       body.replace("in x]", "in x if scale]"), body.replace("in x]", "in x for _ in y]"),
                       body.replace("sample", "scale"), body.replace("/ scale", "/ (scale or 1)")):
            with self.subTest(change=change):
                self.assertEqual(locations(change), [])
        self.assertEqual(locations(body, "x, min"), [])
        self.assertEqual(locations("return [v / len(x) for v in x]"), [])

    def test_intersection_and_union_allow_reordered_members_and_copies(self):
        body = "a = set(x)\nb = set(y)\nc = set(z)\nu = b | a\nn = len(u)\nreturn len(a & b) / n"
        self.assertEqual(locations(body), [7])
        self.assertEqual(locations("return len(set(x) & set(y)) / len(set(x) | set(y))"), [2])
        for change in (body.replace("b | a", "b | c"), body.replace("a & b", "a | b"),
                       body.replace("return len", "if not u: return 0\nreturn len"),
                       "if not x: return 0\n" + body):
            self.assertEqual(locations(change), [])
        self.assertEqual(locations(body, "x, y, z, set"), [])

    def test_a_numeric_default_does_not_replace_an_explicit_zero(self):
        body = 'a = x.get("count", 1)\nb = x.get("hours", 24)\nreturn a / b'
        self.assertEqual(locations(body), [4])
        self.assertEqual(locations('return 1.0 / x.get("frequency", 0.1)'), [2])
        for change in (body.replace('"hours"', '"count"'), body.replace("b = x", "b = y"),
                       body.replace("b = x", "b = unknown"), body.replace("24", "None"),
                       body.replace("return a", "if b <= 0: return None\nreturn a"),
                       body.replace("a / b", "a / (b or 1)")):
            self.assertEqual(locations(change), [])

    def test_a_guard_on_the_amount_can_leave_a_product_or_capacity_unchecked(self):
        self.assertEqual(locations("if x <= 0: return 0\nspeed = y * z\nreturn x / speed"), [4])
        self.assertEqual(locations("if not x: return 0\nreturn (y + x - 1) // y"), [3])
        for change in ("if not y: return 0\nreturn (x + y - 1) // y",
                       "if y * z == 0: return 0\nreturn x / (y * z)",
                       "return (x + z - 1) // y", "return (x + unknown - 1) // y",
                       "if x < y: return None\nreturn x / (y * 2)"):
            self.assertEqual(locations(change), [])

    def test_bounds_and_the_base_of_a_change(self):
        body = "if x < y: return 0\nif x > z: return 1\nreturn (x - y) / (z - y)"
        self.assertEqual(locations(body), [4])
        self.assertEqual(locations("if z <= y: return None\n" + body), [])
        self.assertEqual(locations("if z <= min(y): return None\n" + body), [])
        self.assertEqual(locations("return x / (y % z)"), [])
        self.assertEqual(locations("delta = x - y\nif delta == 0: return 0\nreturn delta / abs(y)"), [4])
        self.assertEqual(locations("delta = x - y\ncopy = delta\nif delta == 0: return 0\nreturn z / copy"), [])
        self.assertEqual(locations("delta = x - y\nif delta == 0: return 0\nreturn z / (x - y)"), [])
        self.assertEqual(locations("if not y: return 0\nreturn (x - y) / abs(y)"), [])
        self.assertEqual(locations("return (x - y) / abs(z)"), [])

    def test_filter_can_remove_all_items_after_checking_the_input(self):
        body = "if not y: return 0\nkeep = [v for v in y if v.active]\nsize = len(keep)\nreturn x // size"
        self.assertEqual(locations(body), [5])
        self.assertEqual(locations(body.replace(" if v.active", "")), [])
        self.assertEqual(locations(body.replace("return x", "if size == 0: return 0\nreturn x")), [])

    def test_numeric_operators_and_guards(self):
        for body in ("n = len(x)\nreturn y % n", "n = x - y\na, b = divmod(z, n)",
                     "if x < 0: return False\nreturn x % y == 0", "if y < 0: return 0\nreturn x // y"):
            self.assertEqual(locations(body), [3])
        self.assertEqual(locations("return divmod(x, y - z)", "x, y, z, divmod"), [])
        self.assertEqual(locations("if y < 1: return 0\nreturn x // y"), [])
        self.assertEqual(locations("n = len(x)\nif not n: return None\nreturn y % n"), [])
        self.assertEqual(locations("return y % len(x)", "x, y: str"), [])
        self.assertEqual(locations("return x % y"), [])

    def test_guard_invalidated_by_rescaling_or_subtraction(self):
        for expr in ("int(y)", "y // 10", "min(y, z)"):
            self.assertEqual(locations(f"scale = {expr}\nreturn x / scale if x else 0"), [3])
            self.assertEqual(locations(f"scale = {expr}\nreturn x / scale if scale else 0"), [])
        body = "if y <= 0: return 0\ny -= z\nreturn x / y"
        self.assertEqual(locations(body), [4])
        self.assertEqual(locations(body.replace("return x", "if not y: return 0\nreturn x")), [])
        self.assertEqual(locations("if y < 1: return 0\nn = z // y\nreturn (x + n - 1) // n"), [4])
        self.assertEqual(locations("if y <= 0: return 0\nreturn x / int(y)", "x, y, int"), [])
        self.assertEqual(locations("if not y: return 0\nreturn x / y"), [])
        self.assertEqual(locations("if y <= 0: return 0\nreturn x / int(y)", "x, y: int"), [])
        self.assertEqual(locations("return x / min(y, z)", "x, y, z, min"), [])

    def test_norm_imports_must_be_unambiguous(self):
        body = "from math import hypot as norm\ndef f(x, y): return 1 / norm(x, y)"
        self.assertEqual([n.lineno for n in inspect_denominators(ast.parse(body))], [2])
        for bad in (body.replace("from math", "from other"), body.replace("f(x, y)", "f(x, y, norm)")):
            self.assertEqual(list(inspect_denominators(ast.parse(bad))), [])

    def test_shared_reductions_and_offsets(self):
        body = "if not x: return 0\nspan = max(x) - min(x)\nreturn span / (len(x) - 1)"
        self.assertEqual(locations(body), [4])
        self.assertEqual(locations(body.replace("len(x)", "len(y)")), [])
        self.assertEqual(locations(body, "x: tuple[int, int]"), [])
        self.assertEqual(locations("n = x.count(2) + x.count(1)\nreturn x.count(1) / n"), [3])
        self.assertEqual(locations("a = sum(v.a for v in x)\nb = sum(v.b for v in x)\nreturn (a - b) / a"), [4])
        self.assertEqual(locations("if not x: return 0\nn = sum(v > 0 for v in x)\nreturn x.count(1) / n"), [4])
        self.assertEqual(locations("a = x['a']\nb = x['b']\na /= b"), [4])
        self.assertEqual(locations("a = x['a']\nb = x['b']\nif b: a /= b"), [])
        self.assertEqual(locations("x /= 5"), [])

    def test_one_unfiltered_tuple_row(self):
        self.assertEqual(locations("return {k: a / b for k, a, b in x}"), [2])
        self.assertEqual(locations("return [a // b for a, b in x]"), [2])
        body = ("d = {}\nfor key, value in x.items():\n"
                "    n = y.get(key, 0)\n    d[key] = value / n\nreturn d")
        self.assertEqual(locations(body), [5])
        self.assertEqual(locations("d = {}\nfor k, a, b in x:\n    d[k] = a / b\nreturn d"), [4])
        for bad in ("return [a / b for a, b in x if b]", "return [a / b for x, b in x]",
                    "return [a / b for a, b in enumerate(x, 1)]", "return [a / b for a, b in x if a]",
                    body.replace("get(key, 0)", "get(key, 1)"), body.replace("n = ", "a = "),
                    body.replace("d[key]", "if not n: continue\n    d[key]")):
            self.assertEqual(locations(bad), [])
