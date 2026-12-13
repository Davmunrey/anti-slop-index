# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Review empty sequences across local transformations. Never execute the samples."""
import ast
import unittest

from scorer.verify_first_item import inspect_first_item


def reads(body, params="items, other", prefix=""):
    source = prefix + "def choose(" + params + "):\n    " + body.replace("\n", "\n    ")
    return [(n.lineno, ast.get_source_segment(source, n)) for n in inspect_first_item(ast.parse(source))]


class MutatingSequences(unittest.TestCase):
    def test_tail_seed_allows_independent_initialization(self):
        body = "rows = []\nfirst = items[0]\ncount = 1\nfor item in items[1:]: pass"
        self.assertEqual(reads(body), [(3, "items[0]")])
        for step in ("items = []", "validate(items)", "count = lookup()", "last = items[0]"):
            self.assertEqual(reads(body.replace("count = 1", step)), [])
        self.assertEqual(reads(body.replace("items[1:]", "other[1:]")), [])

    def test_discarding_the_front_or_back_of_a_split(self):
        for split in ("split(':')[1:]", "rsplit(b':')[:-2]", "lstrip().splitlines()", "rstrip().split()"):
            body = f"parts = items.{split}\nreturn parts[-1]"
            self.assertEqual(reads(body), [(3, "parts[-1]")])
            self.assertEqual(reads("if not items: return\n" + body), [(4, "parts[-1]")])
            self.assertEqual(reads(body + " if parts else None"), [])
        for split in ("split(':')", "rsplit(':')[:1]", "split(sep)[1:]", "partition(':')[1:]",
                      "split('')[1:]", "split(sep=':')[1:]", "partition(':')", "split(':')[::-1]"):
            self.assertEqual(reads(f"parts = items.{split}\nreturn parts[0]"), [])

    def test_partition_guarantees_a_tuple_but_an_individual_piece_can_be_blank(self):
        for expr in ("partition('=')[0]", "rpartition(b':')[-1]"):
            self.assertEqual(reads(f"return items.{expr}"), [])
            body = f"piece = items.{expr}\nwords = piece.split()\nreturn words[0]"
            self.assertEqual(reads(body), [(4, "words[0]")])
            self.assertEqual(reads(body.replace("return", "if not words: return\nreturn")), [])

    def test_filters_and_set_operations_can_remove_everything(self):
        for transform in ("set(items) - set(other)", "set(items) & set(other)", "filter(None, items)"):
            body = f"rows = sorted({transform}, reverse=True)\nreturn rows[0]"
            self.assertEqual(reads(body), [(3, "rows[0]")])
            self.assertEqual(reads(body + " if rows else None"), [])
            for prefix in ("from rules import *\n", "set = filter = custom\n"):
                self.assertEqual(reads(body, prefix=prefix), [])
        for expr in ("set(items) | set(other)", "set(items) - unknown", "filter(None, [1])",
                     "filter(*args, items)", "set(items) - set([1])"):
            self.assertEqual(reads(f"return sorted({expr})[0]"), [])

    def test_offset_validation_cannot_guarantee_a_successor(self):
        body = "if other < 0: return\nremainder = items[other + 2:]\nreturn remainder[0]"
        self.assertEqual(reads(body), [(4, "remainder[0]")])
        for guard in ("other + 2 >= len(items)", "len(items) < other + 3", "items < 0"):
            self.assertEqual(reads(body.replace("other < 0", guard)), [])
        self.assertEqual(reads(body.replace("other + 2", "other - 1")), [])

    def test_reordering_does_not_make_a_filtered_list_nonempty(self):
        template = "rows = [i for i in items if i]\nrows.{}\nreturn rows[-1]"
        for operation in ("reverse()", "sort()", "sort(key=lambda row: row.id)", "sort(reverse=True)"):
            self.assertEqual(reads(template.format(operation)), [(4, "rows[-1]")])
            self.assertEqual(reads(template.format(operation) + " if rows else None"), [])
        for operation in ("append(1)", "sort(key=f())", "reverse(flag=True)", "sort(unknown)"):
            self.assertEqual(reads(template.format(operation)), [])
        self.assertEqual(reads("items.pop(0)\nreturn items[0]", "items: dict"), [])

    def test_consuming_loop_needs_a_new_check_before_the_next_read(self):
        for mutation in ("while items: items.pop()", "while items and items[0] == 0: items.pop(0)",
                         "while items and not items[-1].strip(): items.pop()", "items.pop(0)"):
            self.assertEqual(reads(mutation + "\nreturn items[-1]"), [(3, "items[-1]")])
            self.assertEqual(reads(mutation + "\nif not items: return\nreturn items[-1]"), [])
        for mutation in ("while len(items) > 1: items.pop()", "while other: items.pop()",
                         "while items and len(items) > 1: items.pop()", "while items: items.pop(1)",
                         "while items: items.pop(); break", "while items: items.pop()\nelse: return",
                         "while items: other.pop()", "items.pop(default=0)"):
            self.assertEqual(reads(mutation + "\nreturn items[-1]"), [])

    def test_a_precondition_expires_only_after_possible_shrinkage(self):
        for mutation in ("items.clear()", "items.pop()", "while items: items.pop(0)"):
            guarded = f"if not items: return\n{mutation}\n"
            self.assertEqual(reads(guarded + "return items[0]"), [(4, "items[0]")])
            self.assertEqual(reads(guarded + "return items[0] if items else None"), [])
        for step in ("other.clear()", "items.reverse()", "items.sort()", "items.append(1)"):
            self.assertEqual(reads(f"if not items: return\n{step}\nreturn items[0]"), [])

    def test_local_output_may_stay_empty_when_the_loop_or_condition_fails(self):
        template = "out = []\nfor key, value in items:\n    {}\nreturn out[0]"
        for step in ("out.append(value)", "if key: out.append((key, value))"):
            self.assertEqual(reads(template.format(step)), [(5, "out[0]")])
            self.assertEqual(reads(template.format(step) + " if out else 0"), [])
        for step in ("pass", "other.append(value)", "if key: out.append(render(value))", "out.append(*values, x)",
                     "if key: out.append(value)\n    else: break", "out = [value]"):
            self.assertEqual(reads(template.format(step)), [])
        body = template.format("out.append(key)")
        for altered in (body.replace("key, value", "out, key"), body.replace("in items", "in [1]"),
                        body.replace("key, value", "items, key"), body.replace("out = []", "out = [0]")):
            self.assertEqual(reads(altered), [])


class LocalProducers(unittest.TestCase):
    def test_import_identity_is_required_for_library_producers(self):
        for prefix, producer in (
                ("import re as rx", "rx.findall('[a-z]', items)"),
                ("from re import findall as matches", "matches('a', items, 0)"),
                ("from collections import deque", "deque(x for x in items if x)"),
                ("import collections", "collections.deque(items)"),
                ("import heapq", "heapq.nsmallest(2, items, key=str)")):
            body = f"result = {producer}\nreturn result[-1]"
            self.assertEqual(reads(body, prefix=prefix + "\n"), [(4, "result[-1]")])
            self.assertEqual(reads(body + " if result else None", prefix=prefix + "\n"), [])
            self.assertEqual(reads(body), [])
            self.assertEqual(reads(body, prefix=prefix + "\nfrom other import *\n"), [])
        for prefix in ("import re\nre = proxy\n", "import alternate as re\n", "from . import re\n"):
            self.assertEqual(reads("return re.findall('word', items)[0]", prefix=prefix), [])
        for expr in ("heapq.nlargest(n, items)", "heapq.nsmallest(0, items)", "heapq.nlargest(1, unknown)"):
            self.assertEqual(reads(f"return {expr}[0]", prefix="import heapq\n"), [])

    def test_lazy_rows_must_be_materialized_before_access(self):
        generator = "stream = (x for x in items if x.enabled)\n"
        for producer in ("list(stream)", "heapq.nlargest(3, stream)"):
            body = generator + f"stream = {producer}\nreturn stream[0]"
            self.assertEqual(reads(body, prefix="import heapq\n"), [(5, "stream[0]")])
        self.assertEqual(reads(generator + "return stream[0]"), [])
        self.assertEqual(reads(generator + "stream = [1]\nreturn list(stream)[0]"), [])

    def test_a_guarded_input_does_not_guarantee_a_pair(self):
        guard = "if not items: return\n"
        for inner in ("zip(items, other)", "map(f, other)", "map(f, items, other)"):
            body = f"result = list({inner})\nreturn result[0]"
            self.assertEqual(reads(guard + body), [(4, "result[0]")])
            self.assertEqual(reads(body, prefix="map = zip = custom\n"), [])
            self.assertEqual(reads(guard + body + " if result else None"), [])
        for inner in ("zip(items, items)", "map(f, items)", "zip(items, [1])", "zip(items, other, strict=True)"):
            self.assertEqual(reads(guard + f"return tuple({inner})[0]"), [])

    def test_nested_row_requires_an_independent_guard(self):
        body = "if not items: return\nrow = items[-1]\nreturn row[0]"
        for args in ("items", "items: list[str]", "items: list[list[int]]"):
            self.assertEqual(reads(body, args), [(4, "row[0]")])
            self.assertEqual(reads(body + " if row else None", args), [])
        for args in ("items: list[tuple[int, int]]", "items: list[int]", "items: str", "items: list[dict[int, str]]"):
            self.assertEqual(reads(body, args), [])
        for expr in ("''.join(x[0].lower() for x in items)", "b','.join([x[-1] for x in items])"):
            self.assertEqual(len(reads("return " + expr)), 1)
            self.assertEqual(reads("return " + expr.replace("in items", "in items if x")), [])

    def test_collected_rows_can_be_removed_or_filtered_out(self):
        removed = "rows = list(items)\nif other in rows: rows.remove(other)\nreturn rows[0]"
        self.assertEqual(reads(removed), [(4, "rows[0]")])
        for bad in ("remove(x)", "append(other)", "remove(other, extra=True)"):
            self.assertEqual(reads(removed.replace("remove(other)", bad)), [])
        extended = "out = []\nfor x in items:\n    if x.get('active'): out.extend(x['values'])\nreturn out[0]"
        self.assertEqual(reads(extended), [(5, "out[0]")])
        self.assertEqual(reads(extended.replace("x.get", "other.get")), [])
        self.assertEqual(reads(extended + " if out else None"), [])
        self.assertEqual(reads(removed + " if rows else None"), [])

    def test_first_item_as_a_baseline_and_comparing_endpoints(self):
        body = "base = items[0]\nreturn [x / base for x in items]"
        self.assertEqual(reads(body), [(2, "items[0]")])
        self.assertEqual(reads(body.replace("x / base for x", "base for base")), [])
        self.assertEqual(reads(body.replace("in items", "in other")), [])
        comparison = "previous = items[:-1]\nreturn previous[-1] != items[-1]"
        self.assertEqual(reads(comparison), [(3, "previous[-1]")])
        self.assertEqual(reads(comparison.replace("return", "return previous and")), [])

    def test_sequence_producers_and_explicit_defaults(self):
        for producer in ("items.split(maxsplit=2)", "items.rsplit(None, maxsplit=1)", "memoryview(items)",
                         "items.get('active', [42])"):
            body = f"seq = {producer}\nreturn seq[0]"
            self.assertEqual(reads(body), [(3, "seq[0]")])
            self.assertEqual(reads(body + " if seq else None"), [])
        self.assertEqual(reads("return items.get('active', [42])[0]", "items: dict[str, tuple[int]]"), [])
        self.assertEqual(reads("return memoryview(items)[0]", prefix="memoryview = custom\n"), [])
        self.assertEqual(reads("return items.split(' ', maxsplit=1)[0]"), [])
        self.assertEqual(reads("return items.strip(chars=' ').splitlines()[0]"), [])
        self.assertEqual(reads("return items.get(key='k', default=[])[0]"), [])
        self.assertEqual(reads("return deque(items)[0]", prefix="from collections import deque\ndeque = x\n"), [])
