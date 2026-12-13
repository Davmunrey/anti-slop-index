# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Review source alone, without importing the sample programs."""
import ast
import unittest

from scorer.verify_first_item import inspect_first_item


def reads(body, params="items", prefix=""):
    source = prefix + "def choose(" + params + "):\n    " + body.replace("\n", "\n    ")
    return [(node.lineno, ast.get_source_segment(source, node)) for node in inspect_first_item(ast.parse(source))]


class SequenceFlow(unittest.TestCase):
    def test_returning_one_item_is_a_boundary_even_without_annotations(self):
        for params in ("items", "items: list[int]", "items: Sequence", "items: tuple[str, ...]", "items: str"):
            for index in ("0", "-1"):
                expr = f"items[{index}]"
                self.assertEqual(reads("return " + expr, params), [(2, expr)])
                self.assertEqual(reads(f"return {expr} if items else None", params), [])
        for params in ("items: tuple[int]", "items: dict[int, str]", "items: 'Custom'", "items: Matrix"):
            self.assertEqual(reads("return items[0]", params), [])
        for expr in ("items[:1]", "items[1]", "items[-2]", "items[-True]", "items[False]", "items and items[0]"):
            self.assertEqual(reads("return " + expr), [])
        self.assertEqual(reads("return self[0]", "self"), [])

    def test_split_without_a_separator_can_return_no_parts(self):
        for method in ("split()", "strip().rsplit()", "split(None, 1)", "splitlines()"):
            expr = f"items.{method}[0]"
            self.assertEqual(reads(f"return {expr}.lower()"), [(2, expr)])
            body = f"parts: list = items.{method}\nwords = parts\nreturn words[-1]"
            self.assertEqual(reads(body), [(4, "words[-1]")])
        for method in ("split(',')", "rsplit('|', 1)", "split(sep)", "split(sep=',')", "partition(' ')"):
            self.assertEqual(reads(f"return items.{method}[0]"), [])

    def test_materialized_sequences_and_filters(self):
        for producer in ("sorted(items)", "sorted((x for x in items if x), key=str)",
                         "[x for x in items if x > 0]", "list(items)", "tuple(x for x in items)"):
            with self.subTest(producer=producer):
                self.assertEqual(reads(f"matches = {producer}\nreturn matches[0]['label']"), [(3, "matches[0]")])
                self.assertEqual(reads(f"return {producer}[-1]"), [(2, producer + "[-1]")])
                self.assertEqual(reads(f"matches = {producer}\nreturn matches[0] if matches else 0"), [])
        for prefix in ("sorted = custom\n", "from module import *\n"):
            self.assertEqual(reads("return sorted(items)[0]", prefix=prefix), [])
        for expr in ("sorted([1])", "sorted(others)", "list(items, extra=True)", "list(items) or [1]",
                     "[1, *items]", "[x for x in others]"):
            self.assertEqual(reads(f"values = {expr}\nreturn values[0]"), [])

    def test_guards_rebinding_unknown_side_effects_and_aliases(self):
        self.assertEqual(reads("a = items"), [])
        self.assertEqual(reads("a = items\nb = a\nreturn b[0]"), [(4, "b[0]")])
        for step in ("if not a: return None", "if not b: raise ValueError", "assert len(a)", "a.append(1)",
                     "b = [1]", "b = fallback", "validate(a)", "if a: return b[0]\nreturn None"):
            self.assertEqual(reads(f"a = items.split()\nb = a\n{step}\nreturn b[0]"), [])
        self.assertEqual(reads("try: return items.split()[0]\nexcept IndexError: return ''"), [])

    def test_records_and_explicit_empty_mapping_defaults(self):
        for default in ("[]", "()", "''", 'b""'):
            body = f"values = items.get('codes', {default})\ncode = values[0]\nreturn code.upper()"
            self.assertEqual(reads(body, "items: dict"), [(3, "values[0]")])
        self.assertEqual(reads("return items.get('name', '?')[0]"), [])
        self.assertEqual(reads("return items['rows'][0]['label'][:4]"), [(2, "items['rows'][0]")])
        self.assertEqual(reads("return items['rows'][0]"), [(2, "items['rows'][0]")])
        self.assertEqual(reads("return items['rows'][0]", "items: dict[str, tuple[int, str]]"), [])
        for params in ("items: Mapping[str, list[int]]", "items: Record[str, Metadata]"):
            self.assertEqual(reads("return items['rows'][0]", params), [(2, "items['rows'][0]")])
        self.assertEqual(reads("return items['rows'][0].isdigit()"), [(2, "items['rows'][0]")])
        self.assertEqual(reads("if not items['rows']: return ''\nreturn items['rows'][0]['label']"), [])
        self.assertEqual(reads("capture = items['key'][0]\nreturn capture"), [])

    def test_each_iteration_has_a_distinct_precondition(self):
        loop = "out = []\nfor row in items:\n    out.append(row[-1])\nreturn out"
        self.assertEqual(reads("for row in items: return row[0]"), [(2, "row[0]")])
        self.assertEqual(reads(loop), [(4, "row[-1]")])
        self.assertEqual(reads("return [row[0] for row in items]"), [(2, "row[0]")])
        self.assertEqual(reads("header = items[0]\nreturn [x.strip() for x in header]"), [(2, "items[0]")])
        for params in ("items: list[tuple[int, str]]", "items: str", "items: dict",
                       "items: list[int]", "items: tuple[float, ...]"):
            self.assertEqual(reads(loop, params), [])
        self.assertEqual(reads("return [row[-1] for row in items if row]"), [])
        self.assertEqual(reads(loop.replace("out.append", "if not row: continue\n    out.append")), [])
        self.assertEqual(reads(loop.replace("row[-1]", "other[-1]")), [])

    def test_rejecting_a_delimiter_still_allows_empty_text(self):
        template = "if {}: return False\nreturn items[0] == '#'"
        self.assertEqual(reads(template.format("'/' in items")), [(3, "items[0]")])
        for guard in ("not items", "'/' not in items", "not items or '/' in items", "'' in items"):
            self.assertEqual(reads(template.format(guard)), [])

    def test_a_nonempty_input_can_still_leave_an_empty_result(self):
        guard = "if not items: return None\n"
        for producer in ("items[2:]", "items[:-1]", "items.split()", "items.rstrip()",
                         "[x for x in items if x]", "sorted(x for x in items if x)"):
            read = f"selected = {producer}\nreturn selected[0]"
            self.assertEqual(reads(guard + read), [(4, "selected[0]")])
            self.assertEqual(reads(guard + read.replace("selected[0]", "items[0]")), [])
            self.assertEqual(reads(guard + read + " if selected else None"), [])
        self.assertEqual(reads("if len(items) == 0: return\nreturn items[1:][0]"), [(3, "items[1:][0]")])
        self.assertEqual(reads("if len(items) < 2: return\nreturn items[1:][0]"), [])
        for producer in ("items[:1]", "items[::-1]", "list(items)", "sorted(items)",
                         "[x for x in items]", "tuple(x for x in items)"):
            self.assertEqual(reads(guard + f"return {producer}[0]"), [])

    def test_boundary_in_a_loop_test_or_per_row_transformation(self):
        loop = "values = list(items)\nwhile not values[-1].strip(): values.pop()\nreturn values"
        self.assertEqual(reads(loop), [(3, "values[-1]")])
        self.assertEqual(reads(loop.replace("while not", "while values and not")), [])
        self.assertEqual(reads("while items[0].isspace(): items.pop(0)"), [(2, "items[0]")])
        rows = "return [row[0].strip() for row in items]"
        self.assertEqual(reads(rows), [(2, "row[0]")])
        self.assertEqual(reads(rows.replace("items]", "items if row]")), [])

    def test_reassigning_the_parameter_invalidates_its_character_guard(self):
        source = "if not items: return False\nitems = items.strip()\nreturn items[0] == '/'"
        self.assertEqual(reads(source, "items: str"), [(4, "items[0]")])
        self.assertEqual(reads(source.replace("return items[0]", "return items and items[0]")), [])
        self.assertEqual(reads(source.replace("return items[0]", "if not items: return False\nreturn items[0]")), [])

    def test_quantile_position_requires_the_same_unchecked_sequence(self):
        body = "ordered = sorted(items)\ni = len(ordered) // 4\nreturn ordered[i]"
        self.assertEqual(reads(body), [(4, "ordered[i]")])
        self.assertEqual(reads("return items[len(items) // 2]"), [(2, "items[len(items) // 2]")])
        self.assertEqual(reads("return items[len(items) // 2]", "items: dict[int, str]"), [])
        self.assertEqual(reads("if not items: return None\n" + body), [])
        self.assertEqual(reads(body, prefix="from metrics import size as len\n"), [])
        for change in ("len(items) // 4", "len(ordered) // 1", "len(ordered) / 4",
                       "len(ordered) // 4\ni = 0", "len(ordered) // 4\nordered = [1]"):
            self.assertEqual(reads(body.replace("len(ordered) // 4", change)), [])
