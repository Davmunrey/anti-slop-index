# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Check AST sites without importing or evaluating the programs."""
import ast
import unittest

from scorer.verify_precision import inspect_precision


def sites(source):
    return [(n.lineno, n.col_offset, ast.get_source_segment(source, n)) for n in inspect_precision(ast.parse(source))]


class PrecisionTests(unittest.TestCase):
    def test_large_integer_loses_a_factor_after_true_division(self):
        value = 2 * (2**53 + 1)
        self.assertEqual(value // 2 % 2, 1)
        self.assertEqual(value / 2 % 2, 0)
        code = ("def shrink(units: int):\n"
                "    while units and units % 2 == 0:\n"
                "        units /= 2\n")
        self.assertEqual(sites(code), [(3, 8, "units /= 2")])
        self.assertEqual(sites(code.replace("/=", "//=")), [])

    def test_plain_assignment_inside_a_branch(self):
        code = ("import sys\n"
                "def narrow(n: int, step: int):\n"
                "    while n > 1:\n"
                "        if n % step == 0:\n"
                "            n = n / step\n"
                "        else:\n"
                "            return n\n")
        self.assertEqual(sites(code), [(5, 16, "n / step")])
        self.assertEqual(sites(code.replace("n / step", "n / n")), [])

    def test_alias_and_advancing_factor(self):
        code = ("def split(amount):\n"
                "    assert isinstance(amount, int) and amount > 0\n"
                "    part = amount\n"
                "    step = 3\n"
                "    if part > 1:\n"
                "        while part > 1:\n"
                "            if ready(step) and part % step == 0:\n"
                "                record(step)\n"
                "                part = part / step\n"
                "            else:\n"
                "                step += 2\n")
        self.assertEqual(sites(code), [(9, 23, "part / step")])
        for old, new in ((" / ", " // "), ("step += 2", "step += 0.5"), ("step = 3", "step = external()"),
                         ("part = amount", "amount = 0.5\n    part = amount"),
                         ("assert", "if False: assert"), (" and part", " or part"),
                         ("record(step)", "step += 1"), ("part = part /", "part = amount /")):
            with self.subTest(old=old):
                self.assertEqual(sites(code.replace(old, new)), [])

    def test_exit_on_nonzero_remainder(self):
        code = ("async def reduce(size: int, *, base: int):\n"
                "    while size:\n"
                "        if size % base == 0:\n"
                "            record(size)\n"
                "        else:\n"
                "            break\n"
                "        size /= base\n")
        self.assertEqual(sites(code), [(7, 8, "size /= base")])
        for change in ("return", "pass"):
            self.assertEqual(sites(code.replace("break", change)), [])

    def test_unrelated_or_ambiguous_operations(self):
        code = "def scale(value: int):\n    while value % 5 == 0:\n        value /= 5\n"
        for old, new in ((": int", ": float"), (": int", ""), ("5", "5.0"), ("5", "True"), ("5", "1"),
                         ("== 0", "== 0.0"), ("% 5", "% 2"), ("/= 5", "/= f()"), ("% 5", "% f()"),
                         ("value /=", "other /="), ("value /=", "value = int(value)\n        value /="),
                         ("value /=", "break\n        value /="), ("while", "def inner():\n        while"),
                         ("while", "while False: break\n    if")):
            with self.subTest(new=new):
                sample = code.replace(old, new)
                if "inner" in sample:
                    sample = sample.replace("        value /=", "            value /=")
                self.assertEqual(sites(sample), [])
        for prefix in ("int = Alias", "isinstance = custom", "from module import *"):
            self.assertEqual(sites(prefix + "\n" + code), [])
        self.assertEqual(sites("def f(x: int):\n    while x:\n        if x % 2 == 0: x /= 2; break"), [])

    def test_exact_integer_interval_and_literal_factor_keep_the_quotient_exact(self):
        for guard in ("not 1 <= n < 128", "n < 0 or n > 2048", "abs(n) >= 300 or n <= 0",
                      "n.bit_length() > 53 or n < 0", "n not in range(256)"):
            for step in ("n /= 3", "n = n / 3"):
                code = (f"def part(n: int):\n    if {guard}: return 0\n"
                        f"    while n and n % 3 == 0: {step}\n    return int(n)")
                self.assertEqual(sites(code), [], code)
                self.assertEqual(len(sites(code.replace(f"if {guard}: return 0", "pass"))), 1)
        code = ("def part(n: int):\n"
                "    while 0 < n <= 9007199254740992 and n % 2 == 0: n /= 2")
        self.assertEqual(sites(code), [])
        self.assertEqual(len(sites(code.replace("0992", "0993"))), 1)

    def test_incomplete_guards_shadowing_and_unknown_divisors_still_warn(self):
        base = ("def part(n: int, other: int):\n"
                "    if not 0 <= n <= 255: return 0\n"
                "    while n and n % 2 == 0: n /= 2\n")
        for test in ("n > 255", "n < 0", "n < 0 or other > 255", "other < 0 or n > 255",
                     "n < 0 and n > 255", "n < 0 or n.bit_length() > 54", "n <= 0 or n > 99999999999999999",
                     "n not in range(other)", "n not in range(256, other)", "n not in choices(256)",
                     "not 0 <= n <= 1e30", "not 0 <= n >= 255", "not 0 <= other <= 255", "not 0 <= n <= True",
                     "abs(other) > 255 or n < 0", "n < 0 or n.estimate() > 10", "n < 0 or abs(n, 2) > 255"):
            with self.subTest(test=test):
                self.assertEqual(len(sites(base.replace("not 0 <= n <= 255", test))), 1)
        for change in ("pass", "return 0\n    else: pass", "return 0\n    n = other"):
            sample = base.replace("return 0", change)
            self.assertEqual(len(sites(sample)), 1, sample)
        for factor in ("other", "99999999999999999"):
            sample = base.replace("2 == 0: n /= 2", f"{factor} == 0: n /= {factor}")
            self.assertEqual(len(sites(sample)), 1, sample)
        for name, test in (("abs", "abs(n) > 255 or n < 0"), ("range", "n not in range(256)")):
            self.assertEqual(len(sites(f"{name} = custom\n" + base.replace("not 0 <= n <= 255", test))), 1)

    def test_methods_and_direct_exits_use_the_same_unmodified_factor(self):
        code = ("class Parts:\n"
                "    async def reduce(self, n: int, *, factor: int):\n"
                "        while n > factor:\n"
                "            if n % factor: break\n"
                "            n /= factor\n")
        self.assertEqual(sites(code), [(5, 12, "n /= factor")])
        # Each method owns its parameter bindings, including same-named inputs.
        other = code.split("\n", 1)[1].replace("reduce", "split")
        self.assertEqual(sites(code + other), [(5, 12, "n /= factor"), (9, 12, "n /= factor")])
        for condition in ("n % factor != 0", "0 != n % factor"):
            self.assertEqual(sites(code.replace("n % factor", condition)), [(5, 12, "n /= factor")])
        for old, new in (("% factor", "% 2"), ("n % factor", "factor % n"), ("n % factor", "n % factor == 0"),
                         ("n % factor", "n % factor and ready"), ("n % factor", "n % factor != False"),
                         ("break", "pass"), ("break", "break\n            factor += 1"),
                         ("break", "break\n            n = other"), ("break", "break\n            continue"),
                         ("/=", "//="), ("n: int", "n: float"), ("factor: int", "factor: float")):
            with self.subTest(old=old, new=new):
                self.assertEqual(sites(code.replace(old, new)), [])

    def test_range_repeats_a_checked_division_before_or_after_an_integer_cast(self):
        # Casting a rounded float cannot recover the missing unit.
        value = 3 * (2**53 + 1)
        self.assertNotEqual(int(value / 3), value // 3)
        code = ("def unpack(n: int, steps: int):\n"
                "    for _ in range(steps):\n"
                "        if n % 3 != 0: continue\n"
                "        n = int(n / 3)\n"
                "    return n")
        self.assertEqual(sites(code), [(4, 16, "n / 3")])
        fixed = code.replace("range(steps)", "range(2)").replace("!= 0: continue\n        n = int(n / 3)", "== 0: n /= 3")
        self.assertEqual(sites(fixed), [(3, 23, "n /= 3")])
        self.assertEqual(sites(fixed.replace("n % 3 == 0", "0 == n % 3")), [(3, 23, "n /= 3")])
        self.assertEqual(sites(fixed.replace("n /=", "continue; n /=")), [])
        for old, new in (("range(steps)", "range(0)"), ("range(steps)", "range(1)"),
                         ("range(steps)", "range(True)"), ("range(steps)", "range(2, 3)"),
                         ("range(steps)", "range(steps=2)"), ("range(steps)", "settings.range(2)"),
                         ("range(steps)", "range(count)"), ("steps: int", "steps"),
                         ("for _", "for n"), ("for _", "for steps"), ("for _", "for x, y"),
                         ("for _", "steps = 1\n    for _"), ("n / 3", "n // 3"), ("n / 3", "n / 2"),
                         ("int(n / 3)", "round(n / 3)"), ("int(n / 3)", "int(n / 3, 10)"),
                         ("int(n / 3)", "int(n / 3, base=10)"), ("int(n / 3)", "self.int(n / 3)"),
                         ("int(n / 3)", "int(3 / n)"), ("continue", "pass")):
            with self.subTest(old=old, new=new):
                self.assertEqual(sites(code.replace(old, new)), [])
        for prefix in ("int = cast", "from module import *", "from helpers import range"):
            self.assertEqual(sites(prefix + "\n" + code), [])
        guard = "if not 0 <= n <= 256: return 0\n    "
        self.assertEqual(sites(code.replace("for _", guard + "for _")), [])
