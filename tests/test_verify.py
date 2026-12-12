# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Verify local diagnostics, explicit gaps and the absence of source excerpts."""
import io
import json
from contextlib import redirect_stdout
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from scorer import verify, web


class Verify(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.py = self.root / "sample.py"
        self.js = self.root / "app.tsx"
        self.py.write_bytes(b"\xef\xbb\xbfprint(private_name)\r\n")
        self.js.write_text("debugger;", encoding="utf-8")
        self.issue = dict(rule="F821", name="undefined-name", line=1, column=7)

    def cli(self, expected, *args):
        with redirect_stdout(io.StringIO()) as output:
            self.assertEqual(web.code_main(["verify", *map(str, args)]), expected)
        self.assertNotIn("private_name", output.getvalue())
        return output.getvalue()

    def test_findings_include_file_position_problem_correction_and_rule_reference(self):
        with patch.object(verify, "check_python", return_value=[self.issue]) as tool:
            report = self.cli(1, self.py, self.py)
            tool.assert_called_once_with("print(private_name)\r\n", ".py")
        for piece in ('sample.py":1:7', "F821", "no definition", "spelling",
                      "https://docs.astral.sh/ruff/rules/undefined-name/"):
            self.assertIn(piece, report)

    def test_incomplete_preserves_findings_and_lists_all_files_in_order(self):
        missing = self.root / "missing.js"
        js = dict(rule="eslint(no-debugger)", name="no-debugger", line=1, column=1)
        with patch.object(verify, "check_python", return_value=[]), \
                patch.object(verify, "check_js", return_value=[js]) as tool:
            result = json.loads(self.cli(2, "--json", self.py, self.js, missing))
            tool.assert_called_once_with("debugger;", ".tsx")
        self.assertEqual((result["status"], result["finding_count"], result["incomplete_count"]),
                         ("incomplete", 1, 1))
        clean, broken, skipped = result["files"]
        self.assertEqual(clean["status"], "passed")
        self.assertEqual(broken["file"], str(self.js))
        self.assertIn("eslint/no-debugger.html", broken["findings"][0]["reference"])
        self.assertIn("Remove", broken["findings"][0]["fix"])
        self.assertEqual(skipped["file"], str(missing))
        self.assertIn("read", skipped["reason"])
        self.assertIn("permissions", skipped["next_step"])

    def test_clean_run_is_scoped_to_static_checks(self):
        with patch.object(verify, "check_python", return_value=[]):
            self.assertIn("passed  ruff static checks", self.cli(0, self.py))
            self.assertEqual(json.loads(self.cli(0, "--json", self.py))["status"], "passed")

    def test_generic_and_parser_findings(self):
        items = [dict(self.issue, rule="invalid-syntax", name="invalid-syntax"),
                 dict(self.issue, rule="B007", name="unused-loop-control-variable")]
        with patch.object(verify, "check_python", return_value=items):
            report = self.cli(1, self.py)
            self.assertIn("parser", report)
            self.assertNotIn("rules/invalid-syntax", report)
            self.assertIn("Unused loop control variable", report)
            self.assertIn("rules/unused-loop-control-variable/", report)

    def test_each_tool_error_has_a_specific_next_step_without_raw_output(self):
        for error, text in [(FileNotFoundError("private_name"), "Install oxlint"),
                            (PermissionError("private_name"), "permissions"),
                            (ValueError("private_name"), "version"),
                            (subprocess.TimeoutExpired("private_name", 15), "15 seconds")]:
            with self.subTest(error=error), patch.object(verify, "check_js", side_effect=error):
                report = self.cli(2, self.js)
                self.assertIn("app.tsx", report)
                self.assertIn(text, report)
                self.assertIn("incomplete", report)

    def test_reports_why_a_file_could_not_be_checked(self):
        self.assertIn("Cannot read", self.cli(2, self.root / "note.txt"))
        folder = self.root / "folder.js"
        folder.mkdir()
        self.assertIn("regular file", self.cli(2, folder))
        for data, why in [(b"\x00", "UTF-8"), (b"\xff", "UTF-8"), (b"x" * (verify.LIMIT + 1), "2 MiB")]:
            self.py.write_bytes(data)
            self.assertIn(why, self.cli(2, self.py))
        self.assertNotIn("\x1b", self.cli(2, "path\x1b.py"))

    def test_xml_review_is_a_question_about_input_trust(self):
        issue = dict(self.issue, rule="S314", name="suspicious-xml-element-tree-usage")
        with patch.object(verify, "check_python", return_value=[issue]):
            result = self.cli(1, self.py)
            self.assertIn("Trace the XML source", result)
            self.assertIn("trust check", result)

    def test_text_fallback_for_extensionless_unfamiliar_and_markdown_inputs(self):
        for name in ("Makefile", "read.unknown", ".env", "notes.md", "main.rs"):
            path = self.root / name
            path.write_bytes(b"first\n<<<<<<< branch\nprivate_name\x1f")
            report = json.loads(self.cli(1, "--json", path))["files"][0]
            self.assertEqual(report["level"], "text")
            self.assertEqual([(i["rule"], i["line"]) for i in report["findings"]],
                             [("merge-conflict", 2), ("control-character", 3)])
        doc = self.root / "README.md"
        doc.write_bytes("[click]()\n".encode("utf-16"))
        self.assertIn("empty-link", self.cli(1, doc))
        doc.write_text("[docs](guide.md)", encoding="utf-8")
        self.assertIn("Markdown links", self.cli(0, doc))

    def test_stylesheet_balancing_ignores_strings_and_comments(self):
        sheet = self.root / "theme.css"
        sheet.write_text('a { color: red; content: "}"; /* { */ b { } }', encoding="utf-8")
        self.assertIn("CSS blocks", self.cli(0, sheet))
        for source in ("\na {", "\n  }"):
            sheet.write_text(source, encoding="utf-8")
            self.assertIn(':2:3', self.cli(1, sheet))

    def test_file_formats_get_real_diagnostics(self):
        for name, body, rule in [
                ("page.html", b"<img src='x'>", "HTML002"),
                ("settings.json", b"{bad", "json"),
                ("icon.svg", b"<html/>", "SVG001"),
                ("photo.jpg", b"private_name", "asset-structure")]:
            path = self.root / name
            path.write_bytes(body)
            self.assertIn(rule, self.cli(1, path))

    def test_binary_and_lfs_limits_do_not_imply_a_content_review(self):
        binary = self.root / "data.bin"
        binary.write_bytes(b"\0private_name")
        report = json.loads(self.cli(2, "--json", binary))["files"][0]
        self.assertEqual(report["level"], "binary")
        self.assertEqual(report["bytes_read"], 13)
        self.assertEqual(len(report["sha256"]), 64)
        binary.write_bytes(b"version https://git-lfs.github.com/spec/v1\n")
        self.assertIn("LFS", self.cli(2, binary))
        large = verify.review_bytes("large.txt", b"a" * (verify.LIMIT + 1))
        self.assertTrue(large["read_complete"])
        self.assertEqual(large["status"], "incomplete")
