# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Array, missing value and string paths through JavaScript/TypeScript."""
import base64
import json
import os
import unittest
from unittest.mock import patch

from scorer import pr_comment, pr_scan, verify, verify_js_variants


@unittest.skipUnless(os.environ.get("ANTI_SLOP_AST") == "1", "Optional grammars")
class ValueFlow(unittest.TestCase):
    def notes(self, code, lang="javascript"):
        from ast_grep_py import SgRoot
        tree = SgRoot(code, lang).root()
        self.assertIsNone(tree.find(kind="ERROR"))
        return list(verify_js_variants.inspect(tree, lang))

    def test_methods_on_mixed_input(self):
        src = ("function privateRoutine(raw, enabled) {\n"
               "  const x = Array.isArray(raw) ? raw.map(String) : String(raw);\n"
               "  if (enabled) { const result = x.trim(); return result; }\n"
               "  return x.join(','); }")
        rows = self.notes(src)
        self.assertEqual([x["line"] for x in rows], [3, 4])
        self.assertIn("array", rows[0]["problem"])
        self.assertIn("string", rows[1]["problem"])
        self.assertNotIn("privateRoutine", json.dumps(rows))
        self.assertEqual(self.notes(src.replace("enabled) { const", "typeof x === 'string') { const")), [])
        self.assertEqual(self.notes(src.replace("enabled) { const", "!Array.isArray(x)) { const")), [])

    def test_first_item_after_selection(self):
        base = "const tidy = raw => { if (Array.isArray(raw)) raw = raw[0]; "
        alert, = self.notes(base + "const alias = raw; return alias.trim(); }")
        self.assertIn("undefined", alert["problem"])
        for end in ("if (!raw) return; return raw.trim()", "return raw?.trim()", "return raw && raw.trim()",
                    "return raw ? raw.trim() : ''", "return !raw || raw.trim()", "return raw.toString()",
                    "if (raw == null) return; return raw.trim()", "return raw.trim?.()",
                    "if (undefined === raw) return; return raw.trim()", "raw = String(raw); return raw.trim()",
                    "if (typeof raw !== 'string') throw Error(); return raw.trim()",
                    "if (flag || !raw) return; return raw.trim()"):
            self.assertEqual(self.notes(base + end + "; }"), [], end)
        for guard in ("raw.length", "raw.length > 0"):
            self.assertEqual(self.notes(base.replace("Array.isArray(raw)", "Array.isArray(raw) && " + guard)
                                        + "return raw.trim(); }"), [])

    def test_type_annotations_short_circuits_and_narrowing(self):
        src = "export const test = (v: string[] | string) => "
        self.assertEqual(len(self.notes(src + "v.map(String)", "tsx")), 1)
        for use in ("Array.isArray(v) ? v.join('') : v.trim()", "typeof v === 'string' && v.trim()",
                    "Array.isArray(v) || v.trim()", "String(v).split(',')",
                    "{ if (Array.isArray(v)) { return v.map(String); } else return v.trim(); }",
                    "{ if (!Array.isArray(v)) return v.trim(); return v.join('') }"):
            self.assertEqual(self.notes(src + use, "typescript"), [], use)

    def test_unmodeled_effects_and_scopes(self):
        prefix = "function f(x) { if (Array.isArray(x)) { "
        for change in ("x = unknown();", "const {a} = x;", "x++;", "other.x = 1;",
                       "while (again) { x = read(); }", "if (x = get()) return;",
                       "return;"):
            self.assertEqual(self.notes(prefix + change + " return x.trim(); } }"), [], change)
        for src in ("function f(Array) { if (Array.isArray(x)) x.trim() }",
                    prefix + "return x.slice(1).length; } }",
                    prefix + "const f = (x) => x.trim(); } }", prefix + "return x.length; } }",
                    prefix + "return x[1]; } }", prefix + "/*" + " " * 8200 + "*/ x.trim(); } }",
                    "function f(x, flag) { if(Array.isArray(x)) {if(flag) return; else throw Error();} }"):
            self.assertEqual(self.notes(src), [])

    def test_optional_call_shadowing_and_long_conditions(self):
        for lang in ("javascript", "typescript", "tsx"):
            for snippet in ("if (Array.isArray(x)) return x.trim?.()",
                            "const Array = {isArray:()=>true}; if(Array.isArray(x)) return x.trim()",
                            "const y = String(x); if(Array.isArray(x)){let y=[];y.push(1)} return y.trim()",
                            "if(Array.isArray(x)) return " + "x || " * 125 + "x.trim()",
                            "let y; if(Array.isArray(x)) y = 'text'; else y = []; return y.slice(0)"):
                self.assertEqual(self.notes("function f(x) {" + snippet + "}", lang), [])
            self.assertEqual(len(self.notes("function f(x){if(Array.isArray(x)) return x?.trim()}", lang)), 1)

    def test_priority_and_scope_in_github(self):
        src = "\n".join(f"const f{i} = x => Array.isArray(x) ? x.trim() : x;" for i in range(13))
        change = {"filename": "src/file.mjs", "status": "modified", "sha": "a" * 40,
                  "additions": 1, "deletions": 1, "patch": "@@ -13 +13 @@\n-old\n+new"}
        event = {"state": "open", "head": {"sha": "b" * 40}, "changed_files": 1}
        data = src.encode()

        def get(path):
            if path.startswith("git/blobs/"):
                return {"encoding": "base64", "size": len(data), "content": base64.b64encode(data).decode()}
            return [change] if "files?" in path else event

        with patch.object(verify, "check_js", return_value=[]):
            report = pr_scan.scan(get, 5)
            result, = report["files"]
            self.assertIn("Tree-sitter JS flow", result["checks"])
            self.assertTrue(result["calls_limited"])
            self.assertEqual(len(result["advice"]), 10)
            self.assertEqual((result["advice"][0]["line"], result["advice"][0]["scope"]), (13, "changed"))
            self.assertIn("JS-VARIANT001", pr_comment.render(report, 5))
            self.assertEqual(verify.review_bytes("broken.js", b"const f = {")["findings"], [])
