# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Review empty inputs and aliases without executing any of the examples."""
import ast
import unittest

from scorer.verify_first_item import inspect_first_item


def reads(body, params="items, other", prefix=""):
    source = prefix + "def choose(" + params + "):\n    " + body.replace("\n", "\n    ")
    return [(n.lineno, ast.get_source_segment(source, n)) for n in inspect_first_item(ast.parse(source))]


class SequenceGuards(unittest.TestCase):
    def test_consumption_via_an_alias_invalidates_only_that_identity(self):
        prefix = "values = list(items)\na = values\nb = a\nif not a: return\n"
        for step in ("values.clear()", "b.pop()", "old = b.pop(0)", "while b: b.pop()"):
            self.assertEqual(reads(prefix + step + "\nreturn a[-1]"), [(7, "a[-1]")])
            self.assertEqual(reads(prefix + step + "\nif not b: return\nreturn a[-1]"), [])
        for step in ("b.reverse()", "b.sort()", "other.clear()", "b = other\nb.clear()"):
            self.assertEqual(reads(prefix + step + "\nreturn a[0]"), [])
        self.assertEqual(reads(prefix + "b = b[2:]\nreturn b[0]"), [(7, "b[0]")])
        self.assertEqual(reads(prefix + "b = b[2:]\nreturn a[0]"), [])

    def test_local_alias_guards_cover_nested_reads_and_eager_consumers(self):
        guard = "alt = items\nif not alt: return\n"
        for expr in ("items[-1] - items[0]", "bool(items[-1] & 8)", "len(items[0])", "3 * items[0]",
                     "items[0]['field']", "items[len(items) // 2]"):
            self.assertEqual(reads(guard + "return " + expr), [])
        self.assertEqual(reads(guard + "row = items[0]\nreturn row[-1]"), [(5, "row[-1]")])
        self.assertEqual(reads("if not items or not other: return\nreturn other[-1]"), [])
        self.assertEqual(reads("if not items and not other: return\nreturn other[0]"), [])
        self.assertEqual(reads("if not items: return\nif len(items) == 0: return\nreturn items.pop()"), [])

    def test_only_required_operands_of_eager_expressions_are_exposed(self):
        for expr, access in (("len(items[-1])", "items[-1]"), ("bool(items[0] & 4)", "items[0]"),
                             ("6 * items[0]", "items[0]"), ("items[0] + items[-1]", "items[0]")):
            self.assertEqual(reads("count = len(items)\nreturn " + expr), [(3, access)])
            self.assertEqual(reads("return " + expr, "items: dict[int, list[str]]"), [])
        for expr in ("bool(items and items[0])", "len(items[0]) if items else 0",
                     "other() + items[0]", "len(items[0], 1)", "bool(items[0] if items else 1)"):
            self.assertEqual(reads("return " + expr), [])
        for builtin in ("bool", "len"):
            self.assertEqual(reads(f"return {builtin}(items[0])", prefix=f"{builtin} = custom\n"), [])

    def test_filters_can_discard_every_delimited_field(self):
        for expr in ("[x for x in items.rsplit('.') if x]", "tuple(x for x in items.split() if x)",
                     "sorted(x for x in items.splitlines() if x)"):
            self.assertEqual(reads(f"values = {expr}\nreturn values[0]"), [(3, "values[0]")])
            self.assertEqual(reads(f"values = {expr}\nif not values: return\nreturn values[0]"), [])
        for expr in ("[x for x in items.split('.')]", "[x for x in unknown.split('.') if x]",
                     "[x for line in items for x in line if x]"):
            self.assertEqual(reads(f"values = {expr}\nreturn values[0]"), [])

    def test_each_record_in_an_unguarded_row_is_read_eagerly(self):
        for read in ("row[0]['score']", "row[-1]['label'].strip()"):
            self.assertEqual(len(reads(f"return [{read} for row in items]")), 1)
            self.assertEqual(reads(f"return [{read} for row in items if row]"), [])
            self.assertEqual(reads(f"return [{read} for row in items]", "items: list[tuple[Record]]"), [])

    def test_annotated_and_untyped_removals(self):
        body = "value = items.pop()\nreturn value.copy()"
        self.assertEqual(reads(body), [(2, "items.pop()")])
        self.assertEqual(reads("return items.pop(0)", "items: list[str]"), [(2, "items.pop(0)")])
        for arg in ("items: str", "items: bytes", "items: tuple[int, ...]", "items: dict[int, int]", "items: Pool"):
            self.assertEqual(reads(body, arg), [])
        for expr in ("items.pop(k)", "items.pop(1, None)", "items.popleft(1)", "items.pop(default=1)"):
            self.assertEqual(reads("return " + expr), [])
        self.assertEqual(reads("value = items.pop()"), [])
        self.assertEqual(reads("value = items.pop()\nif items: return value"), [])
        self.assertEqual(reads("value = items.pop()\nreturn other"), [])
        self.assertEqual(reads("value = items.pop()\nreturn value", "items: list"), [(2, "items.pop()")])

    def test_guarded_drain_then_consume_from_the_same_queue(self):
        for prefix, annotation in (("import collections as c\n", "c.deque"),
                                   ("from collections import deque\n", "deque[int]"),
                                   ("from typing import Deque as D\n", "D[str]")):
            params = "items: " + annotation
            body = "while items and items[0].get('skip'):\n    items.popleft()\nreturn items.popleft()"
            self.assertEqual(reads(body, params, prefix), [(5, "items.popleft()")])
            self.assertEqual(reads("return items.popleft()", params, prefix), [(3, "items.popleft()")])
            self.assertEqual(reads("return items.pop(0)", params, prefix), [])
            self.assertEqual(reads(body + " if items else None", params, prefix), [])
            self.assertEqual(reads(body.replace("items[0].get('skip')", "len(items) > 1"), params, prefix), [])
            self.assertEqual(reads(body, params), [])

    def test_a_lower_bound_cannot_guarantee_a_window_starts_before_the_end(self):
        prefix = "if not items or other <= 0: return\n"
        body = "offset = (other - 1) * 8\nwindow = items[offset:offset + 8]\nreturn window[0]"
        self.assertEqual(reads(prefix + body), [(5, "window[0]")])
        self.assertEqual(reads(prefix + body + " if window else None"), [])
        for expr in ("other % 8", "other * 0", "unknown * 8", "min(other, len(items)-1)"):
            self.assertEqual(reads(prefix + body.replace("(other - 1) * 8", expr)), [])
        self.assertEqual(reads(prefix + body.replace("window =", "if offset >= len(items): return\nwindow =")), [])
