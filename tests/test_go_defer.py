# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Review Go result handling as text. No compiler or project code runs."""
import base64
import json
import os
import unittest
from unittest.mock import Mock, patch

from scorer import pr_comment, pr_scan, verify

EXAMPLE = """package checkout

func (s *Store) save() error {
    batch, privateErr := s.stage()
    defer func() {
        if privateErr != nil {
            _ = batch.Abort()
        } else {
            privateErr = batch.Finish()
        }
        batch.Release()
    }()
    s.count()
    return privateErr
}
"""
FIXED = EXAMPLE.replace("save() error", "save() (privateErr error)")
SIMPLE = """package checkout
func save() error {
    var failed error
    defer func() { failed = finish() }()
    return failed
}
"""
RULE = "GO-DEFER001"


class OptionalParser(unittest.TestCase):
    def test_no_guess_without_the_optional_parser(self):
        with patch.dict(os.environ, ANTI_SLOP_AST=""):
            item = verify.review_bytes("save.go", EXAMPLE.encode())
        self.assertIn("lexical", item["tool"])
        self.assertNotIn("checks", item)
        self.assertNotIn("advice", item)
        self.assertEqual(item["status"], "passed")


@unittest.skipUnless(os.environ.get("ANTI_SLOP_AST") == "1", "Optional grammars")
class DeferredErrors(unittest.TestCase):
    def advice(self, source):
        item = verify.review_bytes("save.go", source.encode())
        self.assertIn("Tree-sitter", item["checks"][0])
        self.assertEqual(item["status"], "passed")
        self.assertFalse(item["findings"])
        return [note for note in item.get("advice", []) if note["rule"] == RULE]

    def test_assignment_in_the_success_branch_is_too_late_for_an_unnamed_return(self):
        self.assertEqual(self.advice(FIXED), [])
        notes = self.advice(EXAMPLE.replace("\n", "\r\n"))
        self.assertEqual(len(notes), 1)
        note, = notes
        self.assertEqual((note["line"], note["column"]), (3, EXAMPLE.splitlines()[2].index("error") + 1))
        self.assertIn("line 14", note["problem"])
        self.assertIn("line 9", note["problem"])
        self.assertIn("named", note["fix"])
        self.assertIn("Test", note["fix"])
        self.assertNotIn("private", json.dumps(note))
        self.assertNotIn("Finish", json.dumps(note))
        with_type = EXAMPLE.replace("func (s", "type Store struct{}\nfunc (s")
        self.assertEqual([x["line"] for x in self.advice(with_type)], [4])

    def test_local_declarations_and_direct_or_guarded_assignment(self):
        for statement in ("failed = finish()", "if failed == nil { failed = tx.Close() }"):
            for decl in ("var failed error", "failed := work()"):
                with self.subTest(decl=decl, statement=statement):
                    source = SIMPLE.replace("var failed error", decl).replace("failed = finish()", statement)
                    self.assertEqual([x["line"] for x in self.advice(source)], [2])
        self.assertEqual(self.advice(SIMPLE.replace("defer func() { failed = finish() }()", "failed = finish()")), [])

    def test_skip_shadowing_unrelated_assignments_and_other_observers(self):
        for old, new in (
                ("save() error", "save(failed error) error"), ("var failed error", "var other error"),
                ("var failed error", "var failed result"), ("var failed error", "var failed, other error"),
                ("var failed error", "var failed = start()"),
                ("var failed error", "failed := initial"), ("var failed error", "failed := start(); saveCopy(&failed)"),
                ("failed = finish()", "failed := finish(); log(failed)"),
                ("failed = finish()", "unrelated = finish()"), ("failed = finish()", "failed = nil"),
                ("failed = finish()", "failed = finish(); log(failed)"), ("failed = finish()", "failed = finish(failed)"),
                ("failed = finish()", "failed = finish(); failed = nil"),
                ("failed = finish()", "if failed != nil { failed = finish() }"),
                ("failed = finish()", "if failed := work(); failed == nil { failed = finish() }"),
                ("failed = finish()", "if ready { failed = finish() }"),
                ("failed = finish()", "go func() { failed = finish() }()"),
                ("func() { failed = finish() }()", "func(failed error) { failed = finish() }(nil)"),
                ("func() { failed = finish() }()", "func() error { failed = finish(); return failed }()"),
                ("defer func()", "defer cleanup(); defer func()"), ("defer func()", "go func()"),
                ("defer func()", "if exit { return nil }; defer func()"),
                ("defer func()", "outer := func() { log(failed) }; defer func()"),
                ("defer func()", "defer func() { log(failed) }(); defer func()"),
                ("return failed", "return nil"), ("return failed", "return wrap(failed)"),
                ("return failed", "return other"), ("return failed", "return failed, nil"),
                ("save() error", "save() (error, error)"), ("save() error", "save() result"),
                ("func save", "type error = int\nfunc save"), ("func save", "var nil error\nfunc save"),
                ("var failed error", "/*" + " " * 9000 + "*/ var failed error")):
            with self.subTest(change=new[:60]):
                self.assertEqual(self.advice(SIMPLE.replace(old, new)), [])

    def test_skip_unsupported_syntax_and_other_scopes(self):
        for src in ("package p\n// defer func() { failed = finish() }()",
                    "package p\nfunc f() error { return nil }",
                    "package p\nfunc f() error { defer cleanup(); return nil }",
                    "package p\nfunc f() error { defer cleanup(); return err }",
                    "package p\nfunc f() error { defer func() {}(); return err }",
                    "package p\nfunc f() error { defer func() { x := work() }(); return err }",
                    "package p\nfunc f() error { defer func() { err = work() }(); return err }",
                    "package p\nfunc f() error { return func() error { " + SIMPLE.split("{", 1)[1] + "() }",
                    SIMPLE.replace("var failed error", "if ok { var failed error }"),
                    SIMPLE.replace("defer func() { failed = finish() }()", "if ready { defer func() { failed = finish() }() }"),
                    SIMPLE.replace("failed", "_"),
                    SIMPLE.replace("failed = finish()", "failed, other = finish()"),
                    SIMPLE.replace("failed = finish()", "if failed == nil { work(); failed = finish() }")):
            self.assertEqual(self.advice(src), [])
        self.assertNotIn("advice", verify.review_bytes("save.go", (EXAMPLE + "func {").encode()))

    def test_pr_reports_the_signature_without_blocking_or_exposing_source(self):
        for source, expected in ((EXAMPLE, 1), (FIXED, 0)):
            code = source.encode()
            sha = "b" * 40
            event = dict(state="open", head={"sha": sha}, changed_files=1)
            change = dict(filename="save.go", status="modified", sha="a" * 40, additions=1, deletions=1,
                          patch="@@ -3 +3 @@\n-" + (FIXED if expected else EXAMPLE).splitlines()[2]
                                + "\n+" + source.splitlines()[2])
            blob = dict(size=len(code), encoding="base64", content=base64.b64encode(code).decode())
            get = Mock(side_effect=[event, [change], blob, event])
            report = pr_scan.scan(get, 7, expected=sha)
            notes = report["files"][0].get("advice", [])
            self.assertEqual(len(notes), expected)
            self.assertFalse(pr_comment.needs_review(report))
            body = pr_comment.render(report, 7, "example/shop")
            self.assertEqual(RULE in body, bool(expected))
            self.assertNotIn("privateErr", body)
            if expected:
                self.assertEqual(notes[0]["scope"], "changed")
                self.assertIn("/save.go#L3", body)
                self.assertIn("non-blocking", body)
