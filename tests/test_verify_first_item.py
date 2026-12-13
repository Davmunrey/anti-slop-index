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

    def test_stripping_a_parameter_can_remove_every_character(self):
        for trim in ("strip", "lstrip", "rstrip"):
            for read in ("label[0]", "label[0].lower()", "label[0].upper()", "label[0].isalpha()"):
                source = f"def initial(raw):\n    label = raw.{trim}()\n    return {read}"
                self.assertEqual(hits(source), [(3, "label[0]")])
                self.assertEqual(hits(source + " if label else None"), [])
                self.assertEqual(hits(source.replace("return", "if not label: return None\n    return")), [])
        for assignment in ("src.strip(prefix)", "src.clean()", "other.strip()", "get().strip()",
                           "src.strip() or '?'", "src.strip() if src else '?'"):
            self.assertEqual(hits(f"def initial(src):\n    label = {assignment}\n    return label[0]"), [])
        for value in ("other[0]", "label[0].upper(5)", "label[0].custom()", "label[1]", "label[:1]"):
            self.assertEqual(hits(f"def initial(src):\n    label = src.strip()\n    return {value}"), [])

    def test_first_character_comparisons_skip_guards_and_non_character_operands(self):
        for expr in ("row[i][0] == '!'", "'#' != row[i][0]", "row[i][0] != ' '"):
            source = f"def check(row, i):\n    return {expr}"
            self.assertEqual(hits(source), [(2, "row[i][0]")])
            self.assertEqual(hits(source.replace("return", "if not row[i]: return False\n    return")), [])
        for expr in ("row[i][0] == 'ok'", "row[i][0] == 1", "row[i][0] == other",
                     "row[i][0] == ''", "row[i][0] is None", "row[i][0] == 'a' == other",
                     "row[i] and row[i][0] == 'a'", "row[i][0] == 'a' if row[i] else False"):
            self.assertEqual(hits(f"def check(row, i, other): return {expr}"), [])

    def test_seed_before_indexed_tail_requires_the_builtin_range_and_length(self):
        code = ("def count(values):\n    changes = 0\n    prior = values[0]\n"
                "    for j in range(1, len(values)):\n        changes += values[j] != prior\n"
                "        prior = values[j]\n    return changes")
        self.assertEqual(hits(code), [(3, "values[0]")])
        for prefix in ("range = custom", "from metrics import size as len", "from helpers import *"):
            self.assertEqual(hits(prefix + "\n" + code), [])
        for old, new in (("changes = 0", "if not values: return 0"), ("changes = 0", "values = [1]"),
                         ("changes = 0", "validate(values)"), ("range(1", "range(0"), ("range(1", "other(1"),
                         ("len(values)", "len(other)"), ("len(values)", "len(values), 2"),
                         ("len(values)", "size(values)"), ("len(values)", "len(*values)"),
                         ("len(values)", "len(values, x=1)"), ("len(values)", "len(values), step=2")):
            with self.subTest(new=new):
                self.assertEqual(hits(code.replace(old, new)), [])

    def test_one_suggestion_when_unpacking_also_seeds_a_loop(self):
        code = "def read(rows):\n    a, b = rows[0]\n    for row in rows[1:]: pass"
        self.assertEqual(hits(code), [(2, "rows[0]")])

    def test_fixed_tuple_only_guarantees_the_outer_item(self):
        code = "def read(row: tuple[str, str]): return row[0] == 'X'"
        self.assertEqual(hits(code), [])
        self.assertEqual(hits(code.replace("row[0]", "row[0][0]")), [(1, "row[0][0]")])
        self.assertEqual(hits("def read(rows: tuple[dict]): return rows[0]['name']"), [])
        for annotation in ("tuple[str, ...]", "tuple[()]", "tuple[Unpack[Ts]]", "t.Tuple[str]", "list[str]"):
            self.assertEqual(hits(code.replace("tuple[str, str]", annotation)), [(1, "row[0]")])
        for prefix in ("tuple = custom", "from module import *"):
            self.assertEqual(hits(prefix + "\n" + code), [(2, "row[0]")])

    def test_consuming_the_first_record_at_entry(self):
        for body in ("return items[0]['name']", "name = items[0].strip()", "red, green = items[0]",
                     "return items[0].rstrip()", "return items[0].casefold()"):
            with self.subTest(body=body):
                self.assertEqual(hits("def read(items):\n    " + body), [(2, "items[0]")])
                self.assertEqual(hits("def read(items):\n    if not items: return\n    " + body), [])
        for body in ("return items[0]['field'] if items else None", "return items[0][field]",
                     "return items[0][1]", "return items[0].strip(chars)", "return items[0].pop()",
                     "assert items", "head, *tail = items[0]", "return other[0]['field']",
                     "return items[0][name()]", "return items[-1]['name']", "return items[0].upper()"):
            self.assertEqual(hits("def read(items):\n    " + body), [])

    def test_string_parameter_initials_and_guards(self):
        for expr in ("name[0]", "name[0].upper()", "name[0].lower() + '.'", "'@' + name[0]"):
            self.assertEqual(hits("def init(name: str): return " + expr), [(1, "name[0]")])
            self.assertEqual(hits("def init(name: str): return " + expr + " if name else '?'"), [])
        for prefix in ("str = object", "from module import *"):
            self.assertEqual(hits(prefix + "\ndef init(name: str): return name[0]"), [])
        for expr in ("name[0].upper(1)", "prefix + name[0]", "name[0] + other()", "name[0].rstrip('x')"):
            self.assertEqual(hits("def init(name: str): return " + expr), [])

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
