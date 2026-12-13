# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Verify that change explanations describe only evidence present in the diff."""
from difflib import unified_diff
import unittest

from scorer.change_explain import MAX_LINES, MAX_PATCH, MAX_SECTIONS, explain, hunk_label, is_code, repeats_overview, why


def changed(before, after, path="src/price.py"):
    diff = unified_diff([before], [after], fromfile="old", tofile="new", lineterm="")
    return explain(path, "modified", "\n".join(diff))


class Changes(unittest.TestCase):
    def test_why_tracks_the_observed_change_without_guessing_intent(self):
        examples = (
            ("return total >= cutoff", "return total > cutoff", "exact threshold"),
            ("return total >= cutoff", "return total <= cutoff", "opposite sides"),
            ("return total > 10", "return total > 12", "between"),
            ("return total - tax", "return total + tax", "same inputs"),
            ("def price(a):", "def price(a, b):", "arguments"),
            ("def price(a,b):", "def price(a,*,b):", "positional"),
            ("def price(a,b):", "def price(b,a):", "argument"),
        )
        for before, after, reason in examples:
            with self.subTest(after=after):
                result = changed(before, after)
                self.assertIn(reason, why(result))
                self.assertNotIn("cutoff", why(result))
                self.assertNotIn("price", why(result))
        # A comment and two unrelated edits provide no evidence of a boundary change.
        fallback = why(explain("file.ts", "modified", None))
        for patch in ("-// a > b\n+// a >= b", "-a > b\n+other >= b"):
            self.assertEqual(why(explain("file.ts", "modified", patch)), fallback)
        self.assertNotIn("threshold", fallback)

    def test_branch_edits_explain_the_input_that_can_change_the_result(self):
        for suffix, code, label, check, effect in (
                ("js", "if (secret.offset !== undefined) {", "missing-value check", "zero", "default"),
                ("ts", "if (secret === null) return false;", "missing-value check", "missing", "default"),
                ("py", "if secret is not None:", "missing-value check", "zero", "default"),
                ("tsx", "if (secret.index > -1) {", "numeric guard", "below", "boundary"),
                ("js", "if (secret.length === 0) {", "numeric guard", "above", "boundary"),
                ("py", "if secret.count <= 10:", "numeric guard", "below", "boundary"),
                ("ts", "if (!secret.loaded) {", "truth test", "false", "branch"),
                ("js", "if (secret.finished)", "truth test", "true", "branch"),
                ("py", "if not secret.empty:", "truth test", "false", "branch")):
            with self.subTest(code=code):
                result = explain("file." + suffix, "modified", "@@ -8,0 +9 @@\n+" + code)
                self.assertEqual(result["summary"], "Added 1 " + label + ".")
                self.assertEqual(result["line"], 9)
                self.assertIn(check, result["check"])
                self.assertIn(effect, why(result))
                self.assertNotIn("secret", str(result) + why(result))
        result = changed("if (!secret) {", "if (secret) {", "x.js")
        self.assertIn("Edited lines with truth test", result["summary"])
        self.assertEqual(result["line"], 1)

    def test_branch_evidence_excludes_cosmetic_edits_moves_and_ambiguous_syntax(self):
        for before, after in (("if (ready)", "if ( ready ) {"),
                              ("if (n > -1) {", "if(n>-1){"),
                              ("// if (old)", "// if (new)"),
                              ("", 'const s = "if (hidden) {"'),
                              ("", "if (hidden || other) {"),
                              ("if (ready) {", "if (ready && visible) {"),
                              ("", "if (false) {"),
                              ("", "if (undefined) {"),
                              ("", "if (hidden === undefinedAlias) {"),
                              ("", "if (hidden > -1 && active) {"),
                              ("", "if (hidden()) {"),
                              ("", "if (hidden) return foo()"),
                              ("", "if (hidden) { // expect true")):
            with self.subTest(after=after):
                self.assertEqual(changed(before, after, "x.js")["summary"], "Changed a source file.")
        moved = "@@ -1,2 +1,2 @@\n-if (ready) {\n-old\n+new\n+if(ready){"
        self.assertEqual(explain("file.ts", "modified", moved)["summary"], "Changed a source file.")
        mixed = "@@ -1 +1,2 @@\n-if (x > 0) {\n+if(x>0){\n+if (y > -1) {"
        result = explain("x.ts", "modified", mixed)
        self.assertEqual((result["line"], result["summary"]), (2, "Added 1 numeric guard."))
        self.assertIn("truth test", changed("if not x:", "if notx:")["summary"])
        for path in ("x.py", "x.cpp", "config.json", "x.test.js"):
            self.assertNotIn("numeric guard", explain(path, "modified", "@@ -0,0 +1 @@\n+if (index > -1) {")["summary"])
        self.assertIn("access condition", explain("file.ts", "modified", "+if (user.isAdmin) {")["summary"])
        self.assertIn("excludes equality", changed("if (x >= 0) {", "if (x > 0) {", "file.ts")["summary"])

    def test_unknown_checks_never_become_advice(self):
        for value in ("Review @team", "Test one value", None, ["private"]):
            self.assertEqual(why({"check": value, "summary": "A comparison now includes equality."}), "")
        self.assertEqual(why({}), "")

    def test_statement_evidence_takes_priority_over_new_function_counts(self):
        examples = (
            ("py", 'conn.request("POST", secret, data)', "HTTP request", "timeout"),
            ("py", "response = requests.get(secret)", "HTTP request", "outgoing"),
            ("ts", "const value = await fetch(secret)", "HTTP request", "timeout"),
            ("py", 'key = os.environ.get("secret")', "environment lookup", "missing"),
            ("js", "const key = process.env.secret", "environment lookup", "empty"),
            ("py", 'return {"Authorization": secret}', "authentication header", "credentials"),
            ("py", '"service": Client("https://secret")', "lookup table URL", "destination"),
            ("py", "data = stream.read(secret)", "file read", "oversized"),
            ("py", 'with open(secret, "wb") as file:', "file write", "existing"),
            ("py", "Path(secret).write_text(content)", "file write", "existing"),
            ("ts", "await fs.promises.writeFile(secret, body)", "file write", "read-only"),
            ("py", "subprocess.run(secret)", "subprocess", "exit"),
            ("js", "childProcess.spawn(secret)", "subprocess", "timeout"),
            ("sql", "ALTER TABLE secret ADD name text", "schema statement", "migration"),
            ("ts", 'await db.query("DELETE FROM secret")', "SQL write", "rows"),
            ("py", 'cursor.execute("INSERT INTO secret VALUES (?)", data)', "SQL write", "rollback"),
            ("py", "if not request.user.has_perm(secret):", "access condition", "denied"),
            ("tsx", "if (!req.user.isAdmin) {", "access condition", "signed-out"),
        )
        for suffix, statement, label, check in examples:
            with self.subTest(statement=statement):
                header = "def example():" if suffix == "py" else ""
                diff = f"@@ -0,0 +1,2 @@\n+{header}\n+    {statement}"
                result = explain("private." + suffix, "added", diff)
                self.assertIn("Added 1 " + label, result["summary"])
                self.assertIn(check, result["check"])
                self.assertTrue(why(result))
                self.assertNotEqual(why(result), why(explain("private." + suffix, "added", None)))
                self.assertLessEqual(len(why(result)), 120)
                self.assertEqual(result["line"], 2)
                self.assertNotIn("secret", result["summary"])
                self.assertNotIn("private", str(result))
        result = explain("file.py", "added", "+def first():\n+def second():")
        self.assertIn("2 function declarations", result["summary"])
        self.assertIn("callers", why(result))

    def test_removed_edited_and_moved_calls(self):
        deleted = explain("file.py", "removed", "-subprocess.run(cmd)")
        self.assertIn("Removed 1 subprocess", deleted["summary"])
        self.assertIn("process", why(deleted))
        self.assertNotIn("line", deleted)
        edited = changed("return fetch(a)", "return fetch(b)", "file.ts")
        self.assertIn("Edited", edited["summary"])
        self.assertIn("request", why(edited))
        result = explain("file.ts", "modified", "-fetch(a)\n+fetch(a)\n+fetch(b)\n+fetch(c)")
        self.assertEqual(result["summary"], "Added 2 HTTP request calls.")
        self.assertNotIn("line", result)
        self.assertIn("Removed", explain("test_a.py", "removed", "-assert x")["summary"])
        self.assertIn("Renamed", explain("file.py", "renamed", "+requests.get(url)")["summary"])

    def test_comments_strings_lookalikes_and_env_assignments_are_not_calls(self):
        for path, stmt in (("x.js", "// fetch(secret)"), ("x.ts", 'const s = "fetch(secret)"'),
                           ("x.ts", "process.env.KEY = data"), ("x.py", "os.environ['KEY'] = value"),
                           ("x.py", "with open(path, 'r') as f:"), ("x.py", "mock_requests.get(url)"),
                           ("x.py", 'cursor.execute("SELECT id FROM items")'), ("x.py", "if user.is_admin_label:"),
                           ("x.py", "fetch(url)"), ("x.py", "# os.getenv('key')"), ("x.js", "fetchLater()")):
            with self.subTest(stmt=stmt):
                self.assertEqual(explain(path, "modified", "+" + stmt)["summary"], "Changed a source file.")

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
        self.assertEqual(why(result), why(second))
        self.assertEqual(len({why(part) for part in result["sections"]}), 3)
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
        self.assertNotEqual(why(removed), why(added))
        self.assertNotEqual(why(added), why(result))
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
                self.assertTrue(why(result))
                self.assertNotIn(path, why(result))
        self.assertIn("links", why(explain("src/order.ts", "removed", None)))
        self.assertIn("regression", why(explain("test_order.py", "removed", None)))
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
                self.assertEqual(result, explain("file.ts", "modified", None))
