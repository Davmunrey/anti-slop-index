# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Use the optional parser to check recursive copies without running them."""
import json
import os
import unittest

from scorer import verify_js_copy, verify_types


COPY = """function duplicate(privateRecord) {
  const copy = {};
  for (const [field, item] of Object.entries(privateRecord)) {
    if (item) {
      if (typeof item === 'object') {
        copy[field] = duplicate(item);
        continue;
      }
    }
    copy[field] = item;
  }
  return copy;
}"""

ENCODE = """function encode(data, name = 'root') {
  if (typeof data.toJSON === 'function') { return data.toJSON(); }
  const out = {}
  for (const [k, child] of Object.entries(data)) {
    if (typeof child === "object") {
      if (typeof child.toJSON === 'function') { out[k] = child.toJSON() }
      else { out[k] = encode(child, k) }
      continue
    }
    out[k] = child
  }
  return out
}"""


@unittest.skipUnless(os.environ.get("ANTI_SLOP_AST") == "1", "Optional grammars")
class RecursiveCopy(unittest.TestCase):
    def notes(self, code, ext="js"):
        advice = []
        result = verify_types.inspect_types("copy." + ext, code, suggestions=advice)
        self.assertIsNotNone(result, code)
        self.assertEqual(result[1], [])
        return advice

    def test_nested_array(self):
        for ext in ("js", "ts", "tsx"):
            for code, line in ((COPY, 2), (ENCODE, 3)):
                with self.subTest(ext=ext, code=code):
                    note, = self.notes(code, ext)
                    self.assertEqual((note["rule"], note["line"]), ("JS-COPY001", line))
                    self.assertIn("array", note["problem"])
                    self.assertIn("empty", note["fix"])
                    self.assertNotIn("privateRecord", json.dumps(note))

    def test_optional_serializer_hooks(self):
        src = ENCODE.replace("if (typeof child.toJSON", "const tag = identify(child); if (typeof child.toJSON")
        src = src.replace("else { out", "else if (tag && useTag(child)) { out[k] = tag } else { out")
        note, = self.notes(src)
        self.assertEqual(note["line"], 3)
        self.assertFalse(self.notes(src.replace("tag && useTag(child)", "Array.isArray(child) && tag")))
        self.assertFalse(self.notes(src.replace("tag && useTag(child)", "isList(child)")))
        self.assertFalse(self.notes("const list = Array.isArray; " + src.replace("tag && useTag(child)", "list(child) && tag")))
        alias = "const useTag = Array.isArray; " + src.replace("out[k] = tag", "out[k] = child")
        self.assertFalse(self.notes(alias))
        self.assertFalse(self.notes(src.replace("const tag", "const {tag}")))
        self.assertFalse(self.notes(src.replace("const tag", "const encode")))
        self.assertFalse(self.notes(src.replace("else { out", "else if (tag && save(child)) {} else { out")))
        self.assertFalse(self.notes(ENCODE.replace("else { out[k] = encode(child, k) }", "")))

    def test_arrays_preserved_or_excluded(self):
        for code in (
            COPY.replace("= {};", "= Array.isArray(privateRecord) ? [] : {};"),
            COPY.replace("const copy", "if (Array.isArray(privateRecord)) return privateRecord.map(duplicate); const copy"),
            COPY.replace("if (item)", "if (item && !Array.isArray(item))"),
            COPY.replace("if (item)", "if (item instanceof Map)"),
            COPY.replace("if (item)", "if (Array.isArray(item)) continue; if (item)"),
            COPY.replace("if (typeof", "if (!Array.isArray(item) && typeof"),
            COPY.replace("duplicate(item)", "item.map(duplicate)"),
            COPY.replace("duplicate(item)", "Array.isArray(item) ? item : duplicate(item)"),
            ENCODE.replace("child.toJSON", "child.map"),
        ):
            with self.subTest(code=code):
                self.assertEqual(self.notes(code), [])

    def test_anonymous_declarations_and_partial_input(self):
        from ast_grep_py import SgRoot

        for lang in ("javascript", "typescript", "tsx"):
            for snippet in ("export default function", "function", "export function"):
                root = SgRoot(COPY.replace("function duplicate", snippet), lang).root()
                self.assertEqual(list(verify_js_copy.inspect(root, lang)), [])
        self.assertFalse(self.notes("const list = Array.isArray; " + COPY.replace("if (item)", "if (item && !list(item))")))

    def test_bound_walk(self):
        # Exhaust the local candidate budget with distinct, valid functions.
        copies = "\n".join(COPY.replace("duplicate", f"copy{i}") for i in range(70))
        self.assertEqual(len(self.notes(copies)), 64)

    def test_scope_and_shape(self):
        for old, new in (
            ("const copy", "let copy"), ("= {};", "= {count: 0};"), ("return copy", "return privateRecord"),
            ("Object.entries(privateRecord)", "Object.entries(other)"), ("[field, item]", "[field, , item]"),
            ("duplicate(item)", "duplicate(other)"), ("duplicate(item)", "encode(item)"),
            ("copy[field] = duplicate", "copy[other] = duplicate"), ("copy[field] = item", "copy[field] = 0"),
            ("continue;", ""), ("continue;", "break;"), ("typeof item", "typeof field"),
            ("'object'", "'string'"), ("if (item)", "if (flag)"),
            ("privateRecord) {", "privateRecord, Object) {"),
            ("privateRecord) {", "privateRecord, {Object}) {"),
            ("privateRecord) {", "privateRecord, duplicate) {"),
            ("privateRecord) {", "privateRecord, {duplicate}) {"),
            ("Object.entries(privateRecord)", "Object.entries(privateRecord.children)"),
            ("copy[field] = item;", "return item;"),
            ("continue;\n      }", "continue;\n      } return item;"),
            ("copy[field] = duplicate", "const duplicate = other; copy[field] = duplicate"),
            ("const copy", "/*" + " " * 8192 + "*/ const copy"),
        ):
            with self.subTest(change=new[:50]):
                self.assertEqual(self.notes(COPY.replace(old, new)), [])
        self.assertFalse(self.notes("/*" + COPY + "*/"))
        self.assertFalse(list(verify_js_copy.inspect(None, "python")))
        self.assertEqual(len(self.notes(COPY + "\n" + ENCODE)), 2)
