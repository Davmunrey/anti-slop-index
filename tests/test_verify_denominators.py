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

    def test_scaled_ratios_with_an_input_length(self):
        for expr in ("100 * done // len(tasks)", "100 * (done / len(tasks))",
                     "round(done * 100.0 / len(tasks), 2)", "(done / len(tasks)) * 100"):
            with self.subTest(expr=expr):
                self.assertEqual(lines(f"count = 0\nrate = {expr}\nreturn rate", "done, tasks"), [3])
        tree = ast.parse("class Queue:\n"
                         "    def report(self, /, *, tasks):\n"
                         "        return 100 * (self.done / len(tasks))\n")
        node, = inspect_denominators(tree)
        self.assertIs(node, tree.body[0].body[0].body[0].value.right)

    def test_length_of_a_fixed_nonempty_tuple(self):
        ratio = "return 100 * done // len(teams)"
        self.assertEqual(lines(ratio, "done, teams: tuple[str, str]"), [])
        self.assertEqual(lines(ratio, "done, teams: tuple[str, ...]"), [2])

    def test_input_length_requires_an_unambiguous_builtin(self):
        body = ("def report(done, tasks, limit): return 100 * done / len(tasks), 100 * done / limit.total\n"
                "def other(count, batch): return 100 * count / len(batch)\n")
        self.assertEqual(len(list(inspect_denominators(ast.parse(body)))), 3)
        for prefix in ("from helpers import *", "from helpers import size as len",
                       "def len(tasks): return 1", "len = safe_size"):
            with self.subTest(prefix=prefix):
                # Ambiguous len must not silence an unrelated percentage.
                hits = list(inspect_denominators(ast.parse(prefix + "\n" + body)))
                self.assertEqual([ast.unparse(hit.right) for hit in hits], ["limit.total"])
        self.assertEqual(lines("return 100 * done / len(tasks)", "done, tasks, len"), [])
        self.assertEqual(lines("len = safe_size\nreturn 100 * done / len(tasks)", "done, tasks"), [])

    def test_input_length_skips_guards_writes_and_other_call_shapes(self):
        for guard in ("if not tasks: return 0", "if len(tasks) == 0: raise ValueError",
                      "assert tasks", "validate(tasks)", "tasks = [1]",
                      "n = len(tasks)\nif not n: return 0", "if not tasks: tasks.append(1)"):
            with self.subTest(guard=guard):
                self.assertEqual(lines(f"{guard}\nreturn 100 * done / len(tasks)", "done, tasks"), [])
        for expr in ("100 * done / len(tasks) if tasks else 0", "100 * done / (len(tasks) or 1)",
                     "done / len(tasks)", "100 * done / len(tasks.pending)", "100 * done / len(others)",
                     "100 * done / safe.len(tasks)", "100 * done / len(items=tasks)",
                     "100 * done / len(*tasks)", "100 * done / len(tasks, done)",
                     "100 * done / len([tasks])", "100 * tasks / len(tasks)",
                     "(tasks.append(1), 100 * done / len(tasks))[1]"):
            with self.subTest(expr=expr):
                self.assertEqual(lines(f"return {expr}", "done, tasks"), [])

    def test_percentage_between_two_keys_of_one_input(self):
        for expr in ("100 * batch['arrived'] / batch['due']", "batch['used'] * 100 // batch['quota']",
                     "(batch['paid'] / batch['ordered']) * 100", "100.0 * (batch['a'] // batch['b'])"):
            with self.subTest(expr=expr):
                self.assertEqual(lines(f"rate = {expr}\nreturn rate", "batch"), [2])

    def test_mapping_percentage_requires_two_clear_unguarded_lookups(self):
        ratio = "100 * row['used'] / row['quota']"
        for body in (f"if not row['quota']: return 0\nreturn {ratio}",
                     f"assert row['quota'] > 0\nreturn {ratio}",
                     f"row['quota'] = 1\nreturn {ratio}", f"validate(row)\nreturn {ratio}",
                     f"try: return {ratio}\nexcept ZeroDivisionError: return 0",
                     f"return {ratio} if row['quota'] else 0"):
            with self.subTest(body=body):
                self.assertEqual(lines(body, "row"), [])
        for expr in ("row['a'] / row['b']", "100 * row['a'] / row['a']", "100 * row['a'] / other['b']",
                     "100 * row[0] / row[1]", "100 * row['a'] / row[name]", "100 * row['a'] / row[next_key()]",
                     "100 * row.get('a') / row['b']", "100 * row['a'] / (row['b'] or 1)",
                     "100 * row.data['a'] / row.data['b']", "100 * info['a'] / info['b']",
                     "100 * row['a'] / max(1, row['b'])", "100 * row['a'] / row['b'] + row['c']",
                     "round(100 * row['a'] / row['b'])", "100 * row['a'] / row['']"):
            with self.subTest(expr=expr):
                self.assertEqual(lines(f"return {expr}", "row, other"), [])

    def test_percent_format_and_ratio_of_two_parts(self):
        for expr in ('f"{done / total:%}"', 'f"done {done / total:.1%}"',
                     "100 * done / (done + total)", "done / (total + done) * 100"):
            with self.subTest(expr=expr):
                self.assertEqual(lines(f"return {expr}"), [2])
                self.assertEqual(lines(f"if not total: return 0\nreturn {expr}"), [])
        for expr in ('f"{done / total:.2f}%"', 'f"{done / total!s:%}"', 'f"{done / total:{spec}x}"',
                     "done / (done + total)", "100 * missing / (done + total)", "100 * done / (done + 1)",
                     "100 * done / (done + done)", "100 * done / (done + other)",
                     "100 * done / (done - total)", "100 * done / (done + total or 1)"):
            self.assertEqual(lines(f"return {expr}"), [])
        self.assertEqual(lines("if done + total == 0: return 0\nreturn done * 100 / (done + total)"), [])
        self.assertEqual(lines("validate(done, total)\nreturn done * 100 / (done + total)"), [])
        self.assertEqual(lines("total = 1\nreturn done * 100 / (done + total)"), [])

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

    def test_alias_via_builtin_bool_still_protects_a_formatted_percentage(self):
        body = 'ok = bool(total)\nif not ok: return None\nreturn f"{done / total:.2%}"'
        self.assertEqual(lines(body), [])
        self.assertEqual(lines(body.replace("bool(total)", "total").replace("not ok", "not bool(ok)")), [])
        self.assertEqual(lines(body, "done, total, bool"), [4])
        self.assertEqual(lines(body.replace("bool(total)", "bool(done)")), [4])
        self.assertEqual(lines(body.replace("bool(total)", "ready(total)")), [4])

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
