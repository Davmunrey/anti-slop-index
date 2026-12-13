# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Check completion paths in parsed source without executing the fixtures."""
import os
import unittest

from scorer import verify_js_callbacks


@unittest.skipUnless(os.environ.get("ANTI_SLOP_AST") == "1", "Optional grammars")
class RepeatedCompletion(unittest.TestCase):
    def notes(self, body, language="javascript"):
        from ast_grep_py import SgRoot

        signature = "function scan(rows, done, load, key) {"
        if language != "javascript":
            signature = ("function scan(rows: any[], done: (err: Error | null, value?: unknown) => void, "
                         "load: () => Promise<number>, key: number): void {")
        root = SgRoot(signature + "\n" + body + "\n}", language).root()
        self.assertIsNone(root.find(kind="ERROR"), body)
        return list(verify_js_callbacks.inspect(root, language))

    def test_completion_paths_and_early_returns(self):
        for body, early, later, hint in (
            ("load().then(row => {\nif (!row) done(new Error());\ndone(null, row);\n}, done);",
             3, 4, "return here"),
            ("load().then(function(row) {\nif (row) done(null, row);\ndone(new Error());\n}, /*fail*/ done);",
             3, 4, "return here"),
            ("for (const n of rows) {\nif (n < 0) done(new RangeError());\n}\ndone(null);", 3, 5, "loop"),
            ("for (const row of rows) {\nif (!row.id) done(new Error());\n}\ndone(null);", 3, 5, "loop"),
            ("for (let row of rows) {\nif (row === key) {\ndone(null, row);\n}\n}\ndone(new Error());",
             4, 7, "loop"),
        ):
            for language in ("javascript", "typescript", "tsx"):
                with self.subTest(body=body, language=language):
                    note, = self.notes(body, language)
                    self.assertEqual((note["rule"], note["line"]), ("JS-CALLBACK001", early))
                    self.assertIn(f"line {later}.", note["problem"])
                    self.assertIn(hint, note["fix"])
                    self.assertFalse(self.notes(body.replace("done(", "return done(", 1), language))

    def test_rejection_exception_stays_with_its_handler(self):
        handler = "x => { if (!x) done(new Error()); done(null, x); }"
        for body, expected in (("p.then(H, done);\nrun(H);", 2), ("run(H);\np.then(H, done);", 3)):
            with self.subTest(body=body):
                note, = self.notes(body.replace("H", handler))
                self.assertEqual(note["line"], expected)

    def test_exclusive_handlers_and_ambiguous_references(self):
        handler = "x => { if (!x) done(new Error()); done(null, x); }"
        for body in (
            "p.then(x => done(null, x), done);",
            "p.then(x => { if (!x) { done(new Error()); return; } done(null, x); }, done);",
            "p.then(x => { if (x) done(null, x); done(null); }, done);",
            "p.then(H, done, other);",
            "p.then(H, done); done = other;",
            "done = other; p.then(H, done);",
            "p.then(H, done); register(done);",
            "p.then(other, done); run(H);",
            "p.then(other, done); if (bad) done(new Error()); done(null);",
            "p.then(done, H);",
            "task(H, done);",
            "p.catch(H, done);",
            "p.then(H, done.bind(ctx));",
        ):
            with self.subTest(body=body):
                self.assertEqual(self.notes(body.replace("H", handler)), [])

    def test_iteration_guards_and_visitors(self):
        for body in (
            "for (const n of rows) { if (n) { done(null, n); return; } } done(new Error());",
            "for (const n of rows) { if (n) done(null, n); return; } done(new Error());",
            "for (const n of rows) { if (n) done(null, n); else continue; } done(new Error());",
            "for (const n of rows) { if (false) done(null, n); } done(new Error());",
            "for (const n of rows) { if (false && n) done(null, n); } done(new Error());",
            "for (const [n] of rows) { if (n) done(null, n); } done(new Error());",
            "for (const n of rows) { if (flag) done(null, n); } done(new Error());",
            "for (const n in rows) { if (n) done(null, n); } done(new Error());",
            "for (const n of rows) { if (n) done(null, n); } done(null);",
            "for (const n of rows) { if (n) done('progress', n); } done(null);",
            "for (const n of rows) { if (n) done(); } done();",
            "for (const n of rows) { if (n) done(new Error()); } done();",
            "for (const n of rows) { if (n) done(null, n); } done(result);",
            "for (const n of rows) { if (n) done(null, n); } other(new Error());",
            "for (const done of rows) { if (done) done(null, 1); } done(new Error());",
            "for (const n of rows) { if (n) report(n); } done(null);",
        ):
            with self.subTest(body=body):
                self.assertEqual(self.notes(body), [])
