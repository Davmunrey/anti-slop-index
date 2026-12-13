# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Verify the context of parser errors without installing or running Oxlint."""
import unittest
from unittest.mock import patch

from scorer import pr_bot, pr_comment, verify

PATH = "suite/baselines/reference/compiler/garden.js"
SAMPLE = """//// [tests/cases/compiler/garden.ts] ////

//// [grow.ts]
declare const privateSeed: number;

//// [grow.js]
let result = 5;

//// [grow.d.ts]
declare let result: number;
"""
NOTE = "compiler test snapshot"


class CompilerSnapshots(unittest.TestCase):
    def review(self, path=PATH, text=SAMPLE, lines=(4,), rule="invalid-syntax"):
        raw = [{"line": n, "column": 1, "rule": rule, "name": rule} for n in lines]
        with patch.object(verify, "check_js", return_value=raw):
            result = verify.review_bytes(path, text.encode())
        self.assertEqual(result["status"], "findings")
        self.assertEqual(len(result["findings"]), len(lines))
        for index, item in enumerate(result["findings"]):
            expected = verify.explain("oxlint", raw[index])
            self.assertEqual({**item, "problem": expected["problem"], "fix": expected["fix"]}, expected)
        return result

    def test_only_typescript_sections_get_context_and_still_block(self):
        item = self.review(lines=(4, 7, 10))
        before, emitted, declarations = item["findings"]
        for issue in (before, declarations):
            self.assertIn(NOTE, issue["problem"])
            self.assertIn("may be intentional", issue["problem"])
            self.assertIn("expected output", issue["fix"])
        self.assertNotIn(NOTE, emitted["problem"])
        report = {"files": [item], "sha": "a" * 40, "unscanned": 0, "removed": 0}
        self.assertTrue(pr_comment.needs_review(report))
        for rendered in (pr_comment.render(report, 1), "\n".join(pr_bot._summary_rows(report))):
            self.assertIn(NOTE, rendered)
            self.assertIn("invalid-syntax", rendered)
            self.assertIn("expected output", rendered)
            self.assertNotIn("privateSeed", rendered)

    def test_conformance_baseline_with_options_crlf_and_declaration_only_output(self):
        path = PATH.replace("compiler/garden", "conformance/garden(strict=true)")
        text = SAMPLE.replace("compiler/", "conformance/paths/").replace("//// [grow.js]\nlet result = 5;\n", "")
        result = self.review(path, text.replace("\n", "\r\n"))
        self.assertIn(NOTE, result["findings"][0]["problem"])

    def test_clean_and_incomplete_checks_keep_their_status(self):
        for status, error in (("passed", None), ("incomplete", ValueError)):
            with patch.object(verify, "check_js", return_value=[], side_effect=error):
                report = verify.review_bytes(PATH, SAMPLE.encode())
            self.assertEqual(report["status"], status)
            self.assertEqual(report["findings"], [])

    def test_path_or_partial_markers_do_not_establish_a_snapshot(self):
        for path in ("app/garden.js", PATH.replace("compiler", "conformance"),
                     PATH.replace("garden", "field"), PATH + "x"):
            with self.subTest(path=path):
                self.assertNotIn(NOTE, str(self.review(path)))
        for text in ("let broken = ;\n" * 4, SAMPLE.replace("tests/cases/", "examples/"),
                     SAMPLE.replace("grow.ts", "seed.ts"), SAMPLE.split("//// [grow.js]")[0],
                     SAMPLE.replace("grow.js", "grow.json"), SAMPLE.replace("\n", "\r"),
                     SAMPLE.replace("declare", "\u2028declare"), SAMPLE + " " * (128 * 1024)):
            with self.subTest(text=text[:90]):
                self.assertNotIn(NOTE, str(self.review(text=text)))
        self.assertNotIn(NOTE, str(self.review(lines=(1, 3, 5, 6, 9, 99))))
        self.assertNotIn(NOTE, str(self.review(rule="eslint(no-unused-vars)")))
