# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Follow missed array searches through insertion, next-item reads and counters."""
import json
import os
import unittest

from scorer import verify_js_lookup


@unittest.skipUnless(os.environ.get("ANTI_SLOP_AST") == "1", "Optional grammars")
class LookupPaths(unittest.TestCase):
    def notes(self, body):
        from ast_grep_py import SgRoot
        tree = SgRoot("function order(items, ids, record) {\n" + body + "\n}", "typescript").root()
        self.assertIsNone(tree.find(kind="ERROR"), body)
        return list(verify_js_lookup.inspect(tree, "typescript"))

    def test_following_item(self):
        for body in ("const i = items.indexOf(record);\nreturn items[i + 1]",
                     "const i = items.findLastIndex(match);\nreturn items[1 + i]",
                     "const i = items.lastIndexOf(record);\nreturn items[(i + 1)]"):
            with self.subTest(body=body):
                note, = self.notes(body)
                self.assertIn("first item", note["problem"])
                self.assertEqual(note["line"], 3)
        for tail in ("if (i < 0) return; return items[i + 1]", "return ids[i + 1]",
                     "return items[i + 2]", "return items[i - 1]", "return items[i + offset]",
                     "return i + 1", "return items[i + '1']", "return items[(i + 1) % items.length]",
                     "return i < 0 ? undefined : items[i + 1]"):
            with self.subTest(tail=tail):
                self.assertFalse(self.notes("const i = items.indexOf(record); " + tail))

    def test_inserting_before_a_missing_anchor(self):
        for method in ("splice", "toSpliced"):
            body = f"const p = items.findIndex(x => x.primary);\nitems.{method}(p, 0, record)"
            note, = self.notes(body)
            self.assertIn("before the last", note["problem"])
            self.assertEqual(note["line"], 3)
        for tail in ("items.splice(p, 0)", "items.splice(p, 0, ...ids)", "ids.splice(p, 0, record)",
                     "if (p >= 0) items.splice(p, 0, record)", "items.splice(p < 0 ? items.length : p, 0, record)",
                     "items.splice(p, n, record)"):
            with self.subTest(tail=tail):
                self.assertFalse(self.notes("const p = items.findIndex(match); " + tail))
        self.assertFalse(self.notes("const i = items.indexOf(record); items.splice(i, 0, record)"))

    def test_correlated_counts(self):
        start = "const totals = items.map(() => 0);\n"
        loop = "for (const key of ids) {\nconst pos = items.indexOf(key);\n"
        for update in ("totals[pos] += 1", "totals[pos]++"):
            note, = self.notes(start + loop + update + " }")
            self.assertEqual((note["line"], note["column"]), (5, 8))
            self.assertIn("property", note["problem"])
            self.assertNotRegex(json.dumps(note), "totals|pos\\b|items")
        direct = "const pos = items.indexOf(record); totals[pos] += 1;"
        self.assertEqual(len(self.notes(start + direct)), 1)
        self.assertFalse(self.notes(loop + "totals[pos] += 1 }"))
        for body in (loop + "if(pos !== -1) totals[pos] += 1 }",
                     loop + "other[pos] += 1 }", loop + "totals[pos] ||= 1 }",
                     loop + "totals[pos] + 1 }", loop + "totals[0] += pos }",
                     loop.replace("key", "totals") + "totals[pos] += 1 }",
                     loop.replace("key", "items") + "totals[pos] += 1 }",
                     loop + "box.totals[pos] += 1 }", "totals[items.indexOf(record)]++",
                     loop + "const f = () => totals[pos] += 1 }",
                     loop + "pos !== -1 && (totals[pos] += 1) }",
                     "const x = 1; " + direct, "const pos = items.indexOf(record); ids[pos] += 1;"):
            with self.subTest(body=body):
                self.assertFalse(self.notes(start + body))
        for decl in ("const totals = ids.map(copy);", "const totals = items.filter(yes);",
                     "const totals = items.map(copy), a = 1;", "let totals = items.map(copy);"):
            with self.subTest(decl=decl):
                self.assertFalse(self.notes(decl + direct))
