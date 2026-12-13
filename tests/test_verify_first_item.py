# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Use parser input only, including the examples with deliberately invalid calls."""
import ast
import unittest
from textwrap import dedent

from scorer.verify_first_item import inspect_first_item


def hits(source):
    source = dedent(source)
    return [(node.lineno, ast.get_source_segment(source, node)) for node in inspect_first_item(ast.parse(source))]


class FirstItem(unittest.TestCase):
    def test_seed_and_tail_consume_the_same_input(self):
        source = '''
            def compress(records: list[int], /):
                """Combine adjacent equal records."""
                output = [records[0]]
                for record in records[1:]:
                    output.append(record)
                return output

            def minimum(*, values):
                smallest: int = values[0]
                for current in values[1:]:
                    smallest = min(smallest, current)
                return smallest
        '''
        self.assertEqual(hits(source), [(4, "records[0]"), (10, "values[0]")])

    def test_ignore_unrelated_reads_and_protected_seeds(self):
        for prefix, seed, loop in [
                ("if not items: return []", "[items[0]]", "items[1:]"),
                ("assert len(items)", "items[0]", "items[1:]"),
                ("items = fallback", "items[0]", "items[1:]"),
                ("", "items[0] if items else 0", "items[1:]"),
                ("", "[items[False]]", "items[1:]"),
                ("", "[items[0], items[1]]", "items[1:]"),
                ("", "items[0]", "others[1:]"),
                ("", "items[0]", "items[2:]"),
                ("", "items[0]", "items[1:4]"),
                ("", "items[0]", "items[1::2]"),
                ("", "items[0]", "items"),
                ("", "items[0]", "source()[1:]"),
                ("", "local[0]", "local[1:]")]:
            with self.subTest(prefix=prefix, seed=seed, loop=loop):
                source = f"def scan(items):\n    {prefix}\n    result = {seed}\n    for value in {loop}: pass"
                self.assertEqual(hits(source), [])
        self.assertEqual(hits("def read(values):\n    first = values[0]\n    return first"), [])

    def test_character_predicates_on_inputs_or_entries(self):
        source = '''
            def parse(text):
                return not text[0].isdigit()

            async def active(data, i, enabled):
                if enabled:
                    flag = data.rows[i][0].isalpha()
                    return flag

            def inspect(lines):
                if lines[2][0].isspace():
                    return True
        '''
        self.assertEqual(hits(source), [(3, "text[0]"), (7, "data.rows[i][0]"), (11, "lines[2][0]")])

    def test_alias_guard_must_check_both_levels_and_the_right_entry(self):
        for condition, expected in [
                ("not copy or not copy[0]", []),
                ("len(copy) == 0 or len(copy[0]) == 0", []),
                ("not copy", [(4, "row[0][0]")]),
                ("not copy or not copy[1]", [(4, "row[0][0]")]),
                ("not copy or copy[0]", [(4, "row[0][0]")]),
                ("not copy and not copy[0]", [(4, "row[0][0]")]),
                ("not copy or not other[0]", [(4, "row[0][0]")])]:
            with self.subTest(condition=condition):
                source = ("def test(row, other):\n    copy = row\n"
                          f"    if {condition}: return False\n    return row[0][0].isdigit()")
                self.assertEqual(hits(source), expected)

    def test_ignore_guards_rebinding_and_arbitrary_indexing(self):
        for body in [
                "return text and text[0].isdigit()",
                "return text[0].isdigit() if text else False",
                "return text[0].upper()",
                "return text[0].isdigit(other)",
                "return text[1].isalpha()",
                "return 'abc'[0].isalpha()",
                "return lookup()[0].isalpha()",
                "return False\nreturn text[0].isalpha()",
                "raise ValueError\nreturn text[0].isalpha()",
                "return text[i:][0].isalpha()",
                "return text[field()][0].isalpha()",
                "return text[0][1].isspace()",
                "return text[i][0]",
                "return text[0].isalpha",
                "if text: return text[0].isalpha()",
                "if not text: return False\nreturn text[0].isspace()",
                "assert text[i]\nreturn text[i][0].isspace()",
                "if not text.rows[i]: return False\nreturn text.rows[i][0].isspace()",
                "if all(text): return text[i][0].isnumeric()",
                "if enabled:\n    if text: return text[0].isalpha()",
                "text = ['a']\nreturn text[0][0].isalpha()",
                "text.rows = ['a']\nreturn text.rows[0][0].isalpha()",
                "try: return text[0].isdigit()\nexcept IndexError: return False",
                "def nested(): return text[0].isdigit()",
                "return (lambda: text[0].isdigit())()"]:
            with self.subTest(body=body):
                source = "def check(text, i, enabled):\n    " + body.replace("\n", "\n    ")
                self.assertEqual(hits(source), [])

    def test_length_must_be_the_builtin_for_an_alias_guard(self):
        body = ("def test(row):\n    copy = row\n"
                "    if len(copy) == 0 or len(copy[0]) == 0: return False\n"
                "    return row[0][0].isdigit()")
        for binding in ("def len(x): return 1", "from metrics import *", "from metrics import length as len"):
            self.assertEqual(hits(binding + "\n" + body), [(5, "row[0][0]")])
