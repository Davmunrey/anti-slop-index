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
