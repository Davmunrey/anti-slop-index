# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Check percentage and rate advice on parsed input only."""
import ast
import unittest
from textwrap import indent

from scorer.verify_denominators import inspect_denominators


def lines(body, parameters="done, total"):
    source = f"def calculate({parameters}):\n" + indent(body, "    ")
    return [node.lineno for node in inspect_denominators(ast.parse(source))]


class Denominators(unittest.TestCase):
    def test_scaled_ratios_preserve_the_division_location(self):
        for expr in ("done * 100 // total", "100.0 * done / total", "100 * (done / total)",
                     "(done // total) * 100", "round(done * 100 / total, 2)"):
            with self.subTest(expr=expr):
                self.assertEqual(lines(f"return {expr}"), [2])
        tree = ast.parse("async def report(record, /, *, quota):\n"
                         "    rate: float = record.used * 100 // quota.limits.maximum\n"
                         "    return rate\n")
        node, = inspect_denominators(tree)
        self.assertIs(node, tree.body[0].body[0].value)

    def test_elapsed_averages_require_a_variable_increment(self):
        for expr in ("(now() - start) / meter.count", "-(start - clock.read()) / meter.count"):
            with self.subTest(expr=expr):
                body = ("meter.count += delta\n"
                        "if meter.count >= meter.size: meter.finished = True\n"
                        "if clock.read() - meter.previous < 1: return\n"
                        f"meter.history = meter.history[-8:] + [{expr}]")
                self.assertEqual(lines(body, "meter, delta, start"), [5])
        self.assertEqual(lines("total += done\nreturn (read() - previous) / total"), [3])

    def test_checks_and_conditional_paths_prevent_advice(self):
        ratio = "done * 100 / total"
        for body in (
            f"if not total: return 0\nreturn {ratio}",
            f"if total <= 0: raise ValueError\nreturn {ratio}",
            f"if total == 0: total = 1\nreturn {ratio}",
            f"validate(total)\nreturn {ratio}",
            f"assert total > 0\nreturn {ratio}",
            f"if total: return {ratio}",
            f"try: return {ratio}\nexcept ZeroDivisionError: return 0",
            f"return {ratio} if total else 0",
            f"return total and {ratio}",
            f"return lambda: {ratio}",
            f"return [{ratio} for done in values]",
            f"return ((total := 1), {ratio})",
            "return done * 100 / (total or 1)",
            "return done * 100 / max(total, 1)",
            "if not total.limit: return\nreturn done * 100 / total.limit",
            "total = get_limits()\nreturn done * 100 / total.limit",
            "count = max(total, 1)\nreturn done * 100 / count",
        ):
            with self.subTest(body=body):
                self.assertEqual(lines(body), [])

    def test_other_divisions_and_clock_shapes_stay_quiet(self):
        for expr in ("done / total", "done * 5 / total", "done * 100 / 20", "done * 100 / done",
                     "done * 100 / lookup.total", "done * 100 / total[0]", "done * 100 / total.a.b.c.d",
                     "(clock() - start) / total", "(done - start) / total"):
            with self.subTest(expr=expr):
                self.assertEqual(lines(f"return {expr}"), [])
        for prefix in ("total += 1", "total -= done", "total += done\ntotal += done",
                       "if not done: return\ntotal += done", "total += done\nassert total",
                       "done = max(done, 1)\ntotal += done"):
            with self.subTest(prefix=prefix):
                self.assertEqual(lines(prefix + "\nreturn (clock() - start) / total"), [])
        for expr in ("done", "end - start", "clock(zone) - start", "clock(t=0) - start"):
            with self.subTest(expr=expr):
                self.assertEqual(lines(f"total += done\nreturn ({expr}) / total"), [])

    def test_guard_via_alias_or_zero_comparison(self):
        for expr in ("total", "total > 0", "0 < total", "total != 0"):
            with self.subTest(expr=expr):
                self.assertEqual(lines(f"ok = {expr}\nif not ok: return 0\nreturn done * 100 / total"), [])
        self.assertEqual(lines("valid = total.size > 0\nassert valid\nreturn done * 100 / total.size"), [])
        for condition in ("empty = not total\nif empty: return 0", "valid = total == 0\nif valid: raise ValueError",
                          "copy = total\nif copy <= 0: return 0", "copy = total\nif copy == 0: return 0"):
            self.assertEqual(lines(f"{condition}\nreturn done * 100 / total"), [])
        for condition in ("copy = total\nif copy: return 0", "ready = total > 0\nif ready: return 0",
                          "copy = total\nif copy is None: return 0", "empty = total == 0\nif not empty: return 0",
                          "copy = total\nif not copy: pass", "copy = total\nif not done: return 0"):
            self.assertEqual(lines(f"{condition}\nreturn done * 100 / total"), [4])
        for other in ("ok = done", "ok = total > -1", "ok = total != 0\nok = True", "ok = total\nok += done"):
            with self.subTest(other=other):
                self.assertTrue(lines(f"{other}\nif not ok: return 0\nreturn done * 100 / total"))

    def test_an_alias_guard_expires_on_intervening_statements_or_side_effects(self):
        self.assertEqual(lines("ok = total != 0\nif not ok: return 0\ntotal += done\nreturn 100 * done / total"), [5])
        check = "copy = total.size\nif not copy: return 0\n"
        for update in ("total.clear()", "other = total\nother.size = 0"):
            self.assertTrue(lines(check + update + "\nreturn 100 * done / total.size"))
        self.assertEqual(lines(check + "return (total.clear(), 100 * done / total.size)[1]"), [4])
