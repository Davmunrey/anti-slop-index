# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Missing-match advice must read source as data and omit project identifiers."""
import json
import os
import unittest

from scorer import verify_js_lookup


@unittest.skipUnless(os.environ.get("ANTI_SLOP_AST") == "1", "Optional grammars")
class MissingMatches(unittest.TestCase):
    def notes(self, code, lang="javascript"):
        from ast_grep_py import SgRoot
        tree = SgRoot(code, lang).root()
        self.assertIsNone(tree.find(kind="ERROR"), code)
        return list(verify_js_lookup.inspect(tree, lang))

    def test_bad_removal_flows(self):
        for body in (
            "items.splice(items.indexOf(x), 1)",
            "const i = items.lastIndexOf(x); items.toSpliced(i);",
            "let i = items.findIndex(x => x.active); if (i) { items.splice(i, 1) }",
            "var i = items.findLastIndex(function (x) { return x.ok }); if (i) items.splice(i, 2)",
            "function drop(items){ const i=items.findIndex(match); if (!i) return; items.splice(i,1) }",
            "const i = this.items.indexOf(x); // copy\nconst pos = i; const max = 2; this.items.splice(pos, 20)",
        ):
            with self.subTest(body=body):
                note, = self.notes(body)
                self.assertIn("last item", note["problem"])
                self.assertIn("position zero", note["fix"])

    def test_bad_dereferences(self):
        for body in (
            "const city = rows => rows.find(row=> row.id===id).city",
            "function f(rows) { return rows.find(x=>x.ok).name === key }",
            "const {city} = rows.find(row=> row.id===id)",
            "rows.findLast(x=>x.ready)[prop]",
            "const row = rows.find(function (x) {return x.live}); const copy = row; copy.count++",
            "const i = rows.findIndex(x=>x.ok); const row = rows[i]; row.title",
            "rows[rows.indexOf(row)].name",
            "const handler = handlers.find(x=>x.name===name); handler()",
        ):
            with self.subTest(body=body):
                note, = self.notes(body)
                self.assertIn("undefined", note["problem"])

    def test_write_and_non_null_assertion(self):
        code = ("const i = store.privateList.indexOf(payload);\n"
                "store.privateList[i] = payload;\n"
                "const item = store.privateList.find(x => x.sku === sku);\n"
                "const title = (item!).secretName;")
        for lang in ("typescript", "tsx"):
            write, read = notes = self.notes(code, lang)
            self.assertIn("property", write["problem"])
            self.assertEqual((write["line"], write["column"]), (2, 19))
            self.assertEqual((read["line"], read["column"]), (4, 23))
            self.assertEqual(read["rule"], "JS-LOOKUP001")
            self.assertNotRegex(json.dumps(notes), "privateList|payload|secretName")

    def test_guarded_and_unknown_paths(self):
        head = "const i = rows.indexOf(x); "
        for body in (
            "if (i >= 0) rows.splice(i,1)",
            "if (i < 0) return; rows.splice(i,1)",
            "if (i) {}",
            "i !== -1 && rows.splice(i,1)",
            "const entry = rows[i]; if(entry) return entry.name",
            "rows[i]?.name",
            "rows.splice(i,0,x)",
            "rows.splice(0,i)",
            "other.splice(i,1)",
            "rows.slice(i,1)",
            "check(i); rows.splice(i,1)",
            "const after = () => rows.splice(i,1)",
            "let y = getValue(); rows.splice(i,1)",
            "const obj = {run(i) {rows.splice(i, 1)}}",
            "const y = ok ? rows.splice(i,1) : []",
            "const y = ok && rows.splice(i,1)",
            "const y = 1; return i;",
            "const {name} = i",
            "if (!i) return; else if(i>=0) rows.splice(i,1)",
            "return " + "(" * 14 + "rows[i].name" + ")" * 14,
        ):
            with self.subTest(body=body):
                self.assertFalse(self.notes("function remove(rows,x){" + head + body + "}"))

    def test_do_not_guess_about_values_or_guards(self):
        for body in (
            "const row = rows.find(x => x.ok); return row?.id;",
            "const row = rows.find(x => x.ok); return row && row.id;",
            "const row = rows.find(x => x.ok); if (!row) throw Error(); return row.id;",
            "const row = rows.find(x => x.ok); const name = row ? row.name : '';",
            "const fn = handlers.find(x => x.live); fn?.()",
            "const row = rows.find(x => x.ok) ?? {}; return row.name;",
            "const row = rows.find(x => x.ok); return row;",
            "const i = rows.indexOf(x), ok = i > 0; rows.splice(i,1)",
            "const i = rows.indexOf(x);",
            "const i = rows.indexOf(x); /*skip*/ " + "var v=1; " * 9 + "rows.splice(i,1)",
            "let i = rows.indexOf(x); i = 0; rows[i] = rows[0]",
            "return a.b.c.d.e.f.splice(a.b.c.d.e.f.indexOf(x),1)",
            "/* x */" * 10 + "rows.splice(rows.indexOf(x),1)",
            "return " + "(" * 15 + "rows.find(x=>x)" + ")" * 15 + ".name",
            "return " + "(" * 15 + "rows.find(x=>x).name" + ")" * 15,
            "if (!rows.includes(x)) return; /* OK */ rows.splice(rows.indexOf(x),1)",
            "if (rows.includes(x)) {rows.splice(rows.indexOf(x),1)}",
            "return rows.some(x=>x.ok) ? rows.find(x=>x.ok).name : '';",
            "return getRows().splice(getRows().indexOf(x),1);",
            "wrapper.find('.child').remove()",
            "db.find({key: x}).toArray()",
            "db.find().limit(2)",
            "return items[rows.indexOf(x)].name",
            "return rows.find(x=>x.ok)",
            "return rows.find(x => x === '" + "z" * 4100 + "').name",
        ):
            with self.subTest(body=body):
                self.assertFalse(self.notes("function test(rows,x){" + body + "}"))
        self.assertFalse(self.notes("class A {}", "java"))
        self.assertFalse(self.notes("const pos = items.indexOf(x);"))

    def test_sentinel_is_truthy(self):
        for code in (
            "if (tasks.indexOf(item)) log()",
            "const i = tags.indexOf(key); if(i){ return true; } return false",
            "const i = tags.findIndex(match); return i ? 'present' : 'absent'",
        ):
            note, = self.notes("function check(tags, key){ " + code + " }")
            self.assertIn("truthy", note["problem"])
        for code in (
            "if (tasks.indexOf(item) !== -1) log()",
            "const i = tags.indexOf(key); if(i > -1) return true; return false",
            "const i = tags.findIndex(match); return i === 0 ? 'first' : 'other'",
        ):
            self.assertFalse(self.notes("function check(tags, key){ " + code + " }"))

    def test_sentinel_at_and_prefix(self):
        for body, effect in (
            ("const offset = s.lastIndexOf('/'); return s.substring(0, offset)", "prefix"),
            ("return s.slice(0, s.indexOf(':'))", "prefix"),
            ("const position = s.findIndex(match); return s.at(position)?.id", "last item"),
            ("const j = s.indexOf(k); if(0 === j) return; s.splice(j, 1)", "last item"),
            ("const j = s.indexOf(k); if(j > 1) return; s.splice(j, 1)", "last item"),
        ):
            note, = self.notes("function take(s, k) { " + body + " }")
            self.assertIn(effect, note["problem"])
        for body in (
            "return s.slice(1, s.indexOf(':'))",
            "const pos = s.indexOf(k); return pos < 0 ? s : s.slice(0,pos)",
            "const i = s.indexOf(k); return i < 0 ? undefined : s.at(i)?.id",
            "const j = s.indexOf(k); if (j === -1) return; s.splice(j, 1)",
            "const j = s.indexOf(k); if (j <= 0) return; s.splice(j, 1)",
            "const j = s.indexOf(k); if (0 > j) return; s.splice(j, 1)",
            "const j = s.indexOf(k); if (1 <= j) s.splice(j, 1)",
            "return s.at(-1)",
            "return other.at(s.indexOf(k))",
        ):
            self.assertFalse(self.notes("function take(s, k) { " + body + " }"))

    def test_parallel_collections(self):
        src = ("function value(keys, values, id) {\n"
               "  if (keys.length !== values.length) return;\n"
               "  const index = keys.indexOf(id);\n"
               "  return values[index].name;\n}")
        note, = self.notes(src)
        self.assertEqual(note["line"], 4)
        self.assertIn("undefined", note["problem"])
        for safe in (src.replace("values[index].", "values[index]?."),
                     src.replace("return values", "if(index<0) return; return values"),
                     src.replace("keys.length", "other.length"),
                     src.replace("values[index].name", "values[index]")):
            self.assertFalse(self.notes(safe))
        self.assertFalse(self.notes("const x = b[a.indexOf(k)].name"))
        self.assertFalse(self.notes("if (" + "x || " * 850 + "z) {} b[a.indexOf(k)].name"))
        self.assertFalse(self.notes("(" * 14 + "b[a.indexOf(k)].name" + ")" * 14))
