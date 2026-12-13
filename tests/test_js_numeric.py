# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Check numeric guard witnesses and abstention on ambiguous JS and TS paths."""
import json
import os
import unittest

from scorer import verify_js_numeric


@unittest.skipUnless(os.environ.get("ANTI_SLOP_AST") == "1", "Optional grammars")
class NumericInputs(unittest.TestCase):
    def notes(self, code, language="javascript"):
        from ast_grep_py import SgRoot

        root = SgRoot(code, language).root()
        self.assertFalse(root.find(kind="ERROR"))
        return list(verify_js_numeric.inspect(root, language))

    def test_find_the_range_guard_and_keep_names_private(self):
        src = ("export function validate(privateField) {\n"
               "  const secret = Number(privateField);\n"
               "  if (secret < 0 || secret > 80) return false;\n"
               "  return true;\n}")
        item, = self.notes(src)
        self.assertEqual((item["line"], item["column"], item["rule"]), (3, 7, "JS-NUMERIC001"))
        self.assertIn('input "?"', item["problem"])
        self.assertIn("returns true", item["problem"])
        self.assertIn("Number.isFinite", item["fix"])
        self.assertNotIn("secret", json.dumps(item))
        self.assertNotIn("privateField", json.dumps(item))

    def test_number_conversion_and_boundaries(self):
        for convert in ("+x", "parseInt(x)", "parseInt(x, 10)", "parseFloat(x)", "Number.parseFloat(x)",
                        "Number.parseInt(x, 10)", "Number(x)"):
            code = ("const f = (x: string) => {const a: number = " + convert +
                    "; const value = a; if (-2 > value || 3 < value) {throw new RangeError()} return value;}")
            for lang in ("typescript", "tsx"):
                with self.subTest(convert=convert, lang=lang):
                    note, = self.notes(code, lang)
                    self.assertIn("returns NaN", note["problem"])
                    self.assertFalse(self.notes(code.replace("-2 >", "!Number.isFinite(a) || -2 >"), lang))

    def test_conditions_that_can_pass_a_bad_string(self):
        for code in (
            "const a = s => !(+s <= 0 || +s >= 3);",
            "const b = function(s) { var n = Number(s); if (n <= 8) return; else return n; };",
            "class C { test(s) {const n = +s; return n > 99 ? null : n; }}",
            "function f(s){const n = +s; if (n < 5 && n >= 0) return false; return true}",
            "function f(s){let n = parseFloat(s); if (n < 1 && Number.isFinite(n)) return null; return n}",
            "function f(s){const n = Number(s); if (n > 3) return null; /* note */ return true}",
            "function f(s){const n = Number(s); if (n >= 100) return null; return true}",
        ):
            self.assertEqual(len(self.notes(code)), 1, code)

    def test_proven_guards(self):
        for cond in ("!Number.isFinite(n)", "Number.isNaN(n)", "!Number.isInteger(n)",
                     "!Number.isSafeInteger(n)", "n !== n", "n != n", "!(n === n)",
                     "!(n == n)", "!n", "isNaN(n)", "!isFinite(n)"):
            for guard in (f"{cond} || n < 1", f"n < 1 || {cond}"):
                code = f"function f(s){{const n = +s; if ({guard}) return false; return true}}"
                self.assertFalse(self.notes(code), guard)
        for body in ("return n >= 1 && n <= 10", "return n > 5 || n < -3",
                     "if (n < 1) return false; return Number.isFinite(n)",
                     "return n < 0 || !Number.isFinite(n)",
                     "return n > 3 || isNaN(n)",
                     "return n < 1 || n !== n", "return n < 0 || !n",
                     "const finite = isFinite(1); return finite && n > 3",
                     "if (n < 0) return false; return !!n",
                     "if (n < 3) return false; if (!n) throw new Error(); return n",
                     "if (n > 10) return false; return n || 0",
                     "if (n >= 0 && n <= 200) return n; return null",
                     "if (n < 3) return false; return Number.isNaN(n) ? 5 : n"):
            self.assertFalse(self.notes("function f(s){const n = +s; " + body + "}"), body)

    def test_skip_missing_evidence_and_unmodeled_operations(self):
        for body in ("return Number(s)", "const n = +s; return n < 0 ? true : true",
                     "const n = +s; return n < 0 && n > 2 ? false : true",
                     "const n = +s; n++; if (n < 0) return false; return n",
                     "const n = +s; if (n < 1) return false",
                     "const n = +s; if (n < unknown) return false; return n",
                     "const n = +s; return n > 0 ? false : apply(n)",
                     "const n = +s; return n > 0 ? false : Number(n)",
                     "const n = +s; if (n < 0) return false; return ~n",
                     "const n = parseInt(s, 16); if(n >= 5) return false; return true",
                     "const n = +s; if(n < s) return null; return true",
                     "const n = +s; if(n < 2) return null; return n * 1",
                     "const n = +s; {const m = n} if (m < 1) return null; return m",
                     "const n = +s; if (" + "!" * 34 + "(n < 0)) return false; return n"):
            self.assertFalse(self.notes("function f(s){" + body + "}"), body)

    def test_shadowing_and_parameter_shapes(self):
        code = "function f(s){ const n = Number(s); if(n < 0) return false; return true; }"
        for intro in ("const Number = helper;", "import { Number } from 'lib';", "const {Number} = lib;",
                      "function g(Number) {}", "Number.parseInt = custom;", r"const N\u0075mber = other;"):
            self.assertFalse(self.notes(intro + code), intro)
        for param in ("a, s", "s = '3'", "{s}", "s: number", "...s"):
            self.assertFalse(self.notes(code.replace("f(s)", f"f({param})"), "typescript"), param)
        self.assertFalse(self.notes(code.replace("const", " " * 4096 + "const")))
        self.assertFalse(self.notes("async " + code))
        self.assertFalse(self.notes("class C{*f(s){const n = Number(s); if(n < 0) return false; return n}}"))
