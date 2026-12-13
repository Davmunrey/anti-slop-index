# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Verify that change explanations describe only evidence present in the diff."""
from difflib import unified_diff
import unittest

from scorer.change_explain import MAX_LINES, MAX_PATCH, MAX_SECTIONS, explain, hunk_label, is_code, repeats_overview


def changed(before, after, path="src/price.py"):
    diff = unified_diff([before], [after], fromfile="old", tofile="new", lineterm="")
    return explain(path, "modified", "\n".join(diff))


class Changes(unittest.TestCase):
    def test_sections_keep_their_own_evidence_and_coordinates(self):
        diff = ("@@ -1 +1,2 @@\n before\n+more context\n"
                "@@ -10,2 +11,2 @@\n context\n-if x > y:\n+if x >= y:\n"
                "@@ -20 +21 @@\n-return x + y\n\\ No newline at end of file\n+return x - y")
        result = explain("file.py", "modified", diff)
        first, second, third = result["sections"]
        self.assertNotIn("sections_omitted", result)
        self.assertEqual(first["summary"], "Changed a source file.")
        self.assertNotIn("line", first)
        self.assertEqual((first["added"], first["removed"]), (1, 0))
        self.assertEqual(hunk_label(2, second), "Hunk 2 (@@ -10 +11 @@)")
        self.assertEqual((second["line"], third["line"]), (12, 21))
        self.assertIn("includes equality", second["summary"])
        self.assertIn("addition to subtraction", third["summary"])
        self.assertNotEqual(second["check"], third["check"])
        self.assertFalse(repeats_overview(second, result))
        self.assertFalse(repeats_overview(first, result))
        self.assertNotIn("sections", changed("x > y", "x >= y"))

    def test_assertions_can_move_between_hunks_without_a_net_gain(self):
        diff = "@@ -1 +0,0 @@\n-assert x\n@@ -12,0 +12 @@\n+assert y"
        result = explain("test_file.py", "modified", diff)
        self.assertEqual(result["summary"], "Changed a test file.")
        removed, added = result["sections"]
        self.assertIn("fewer assertion", removed["summary"])
        self.assertIn("more assertion", added["summary"])
        self.assertEqual(removed["new_start"], 0)

    def test_clips_sections_but_validates_and_counts_the_whole_diff(self):
        diff = "".join(f"@@ -{i} +{i} @@\n-x\n+y\n" for i in range(1, 351, 10))
        result = explain("settings.json", "modified", diff)
        self.assertEqual((result["hunks"], result["added"], result["removed"]), (35, 35, 35))
        self.assertEqual(len(result["sections"]), MAX_SECTIONS)
        self.assertEqual(result["sections_omitted"], 3)
        self.assertEqual(result["sections"][-1]["old_start"], 311)
        self.assertTrue(repeats_overview(result["sections"][0], result))
        self.assertNotIn("sections", explain("settings.json", "modified", diff + "@@ -355 +355 @@"))

    def test_shipping_boundary_links_to_actual_new_line_without_excerpts(self):
        diff = ("@@ -1 +1,2 @@ private_header\r\n line\r\n+// secret\r\n"
                "@@ -7,2 +8,2 @@\r\n context\r\n-  privateTotal >= secretThreshold;\r\n"
                "+  privateTotal > secretThreshold;\r\n")
        result = explain("private/path.ts", "modified", diff)
        self.assertEqual((result["added"], result["removed"], result["hunks"], result["line"]), (2, 1, 2, 9))
        self.assertIn("excludes equality", result["summary"])
        self.assertIn("below", result["check"])
        for word in ("secret", "private", ">"):
            self.assertNotIn(word, str(result))

    def test_changed_operands_and_signatures(self):
        for before, after, expected in (
                ("if (x < threshold) {", "if (x <= threshold) {", "includes equality"),
                ("if price >= 200:", "if price <= 200:", "reverses direction"),
                ("bool = count > 10", "bool = count > 12", "numeric threshold"),
                ("return price - discount", "return price + discount", "subtraction to addition"),
                ("return x * y;", "return x / y;", "multiplication to division"),
                ("def tax(x): return x / y", "def tax(x): return x * y", "division to multiplication"),
                ("export function fee(n) { return n - 1; }", "export function fee(n) { return n + 1; }",
                 "subtraction to addition"),
                ("export const free = (n: number): boolean => n >= 100;",
                 "export const free = (n: number): boolean => n > 100;", "excludes equality"),
                ("def charge(x,y):", "def charge(x,*,y):", "requires keywords"),
                ("async def charge(x):", "async def charge(x,y):", "from 1 to 2"),
                ("export function fee(n: number) {", "export function fee(n: string) {", "parameter list"),
                ("export const amount = (x: number) => x", "export const amount = (): number => 0", "from 1 to 0")):
            with self.subTest(before=before):
                result = changed(before, after)
                self.assertIn(expected, result["summary"])
                self.assertEqual(result["line"], 1)
        result = explain("policy.JAVA", "modified", "-  x > y\n+  x >= y")
        self.assertIn("includes equality", result["summary"])
        self.assertNotIn("line", result)

    def test_skip_comments_text_ambiguous_pairs_and_unsupported_parameters(self):
        for diff in ("-// a > b\n+// a >= b", "-s = 'x > n'\n+s = 'x >= n'", "-x - y\n+x > y",
                     "-x > y\n+z >= y", "-x > y\n x\n+x >= y", "-a\n-x > y\n+x >= y",
                     "-x > y\n+x >= y\n+z", "-x > y\n+x >= y\n-z\n+a",
                     "@@ -1 +0,0 @@\n-x > y\n@@ -3,0 +3 @@\n+x >= y",
                     "-const x = (n)\n+const x = (n,m)", "-def x(a,b):\n+def x(a, b):",
                     "-def x(a):\n+def y(a,b):", "-def x(a=(1,2)):\n+def x(a=(1,2),b=3):"):
            with self.subTest(diff=diff):
                self.assertEqual(explain("file.ts", "modified", diff)["summary"], "Changed a source file.")
        self.assertEqual(changed("x > y", "x >= y", "docs.md")["summary"], "Changed documentation.")

    def test_path_and_status_fallbacks(self):
        for path, status, summary, check in (
                (".github/workflows/ci.yml", "modified", "workflow", "permissions"),
                ("config.toml", "copied", "Copied", "schema"),
                ("migrations/19.py", "added", "database", "rollback"),
                ("new.sql", "modified", "database", "rollback"),
                ("README.md", "added", "documentation", "links"),
                ("assets/icon.png", "changed", "file", "viewer"),
                ("src/order.ts", "removed", "Removed", "imports"),
                ("test_order.py", "removed", "Removed", "still tested"),
                ("package/price.py", "renamed", "Renamed", "former path"),
                ("bin/app", "mode", "executable bit", "fresh checkout")):
            with self.subTest(path=path):
                result = explain(path, status, None)
                self.assertIn(summary, result["summary"])
                self.assertIn(check, result["check"])
        self.assertTrue(is_code("checkout.TSX"))
        self.assertFalse(is_code("statement.json"))

    def test_counts_declarations_and_assertion_lines_without_claiming_coverage(self):
        for path, diff, expected in (
                ("pkg/new.ts", "+export const f = () => true", "more function"),
                ("pkg/old.py", "-def old(n):", "fewer function"),
                ("pkg/new.test.tsx", "+expect(example).toBe(1)", "more assertion"),
                ("tests/pkg/old.py", "-self.assertEqual(4, total)\n-assert ok", "fewer assertion"),
                ("old_test.go", "+// a comment", "test file")):
            with self.subTest(path=path):
                self.assertIn(expected, explain(path, "modified", diff)["summary"])
        diff = "@@ -1 +0,0 @@\n-def f(x):\n\\ No newline at end of file"
        removed = explain("file.py", "removed", diff)
        self.assertEqual(removed["removed"], 1)
        self.assertIn("Removed", removed["summary"])

    def test_reject_incomplete_or_oversized_patch_before_drawing_conclusions(self):
        for diff in ("", None, 123, "+a" * MAX_PATCH, "+x\n" * MAX_LINES, "invalid", "@@ broken",
                     "@@ -0 +1 @@\n-x\n+y", "@@ -1 +0 @@\n-x\n+y",
                     "@@ -1,3 +1,3 @@\n-x > y\n+x >= y", "-x\n@@ -1 +1 @@\n-x\n+y"):
            with self.subTest(length=len(str(diff))):
                result = explain("file.ts", "modified", diff)
                self.assertEqual(set(result), {"summary", "check"})
