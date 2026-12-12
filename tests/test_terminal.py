# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Exercise terminal presentation through the public scorer CLI without a live terminal."""
import io
import json
import os
import re
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from scorer import slop_score

SGR = re.compile(r"\x1b\[[0-9;:]*m")
DRAFT = ("-", "--stdin-filename", "draft.md")
SAMPLE = "Dear [Recipient Name],\nI hope this helps."


class Terminal(io.StringIO):
    def isatty(self):
        return True


class TerminalTests(unittest.TestCase):
    def cli(self, *args, text=SAMPLE, tty=True, status=0, **env):
        out = Terminal() if tty else io.StringIO()
        err = io.StringIO()
        with patch.dict(os.environ, {"TERM": "xterm-256color", **env}, clear=True), \
                patch("sys.stdin", io.StringIO(text)), redirect_stdout(out), redirect_stderr(err):
            code = slop_score.main(list(args))
        self.assertEqual(code, status, err.getvalue())
        self.assertEqual(err.getvalue(), "")
        return out.getvalue()

    def test_auto_styles_the_terminal_unless_color_is_disabled(self):
        default = self.cli(*DRAFT)
        self.assertRegex(default, SGR)
        self.assertIn("Anti-Slop Index", SGR.sub("", default))
        self.assertEqual(self.cli(*DRAFT, "--theme", "auto", NO_COLOR=""), default)
        for theme in ("auto", "dark", "light"):
            for options in ({"tty": False}, {"NO_COLOR": "1"}, {"NO_COLOR": "0"}, {"TERM": "dumb"}):
                with self.subTest(theme=theme, options=options):
                    self.assertEqual(self.cli(*DRAFT, "--theme", theme, **options),
                                     self.cli(*DRAFT, "--theme", "plain"))

    def test_plain_keeps_the_existing_report_for_scripts(self):
        expected = "draft.md  [writing]  3 words  score 0.0 per 1,000 words\n"
        self.assertEqual(self.cli(*DRAFT, tty=False, text="The build works."), expected)
        self.assertEqual(self.cli(*DRAFT, "--theme", "plain", text="The build works."), expected)

    def test_themes_style_reports_explanations_and_the_rule_list(self):
        for args in (DRAFT, ("--explain", "W022"), ("--list-rules",)):
            with self.subTest(args=args):
                light = self.cli(*args, "--theme", "light")
                dark = self.cli(*args, "--theme", "dark")
                self.assertNotEqual(light, dark)
                for output in (light, dark):
                    self.assertRegex(output, SGR)
                    self.assertIn("W022", SGR.sub("", output))
                plain = self.cli(*args, tty=False)
                self.assertNotIn("\x1b", plain)
                self.assertEqual(self.cli(*args, "--theme", "plain"), plain)
                self.assertEqual(self.cli(*args, "--theme", "dark", NO_COLOR="yes"), plain)

    def test_machine_formats_match_the_pipe_byte_for_byte(self):
        for args in (DRAFT + ("--json",), DRAFT + ("--sarif",),
                     ("--explain", "W022", "--json"), ("--list-rules", "--json")):
            with self.subTest(args=args):
                plain = self.cli(*args, tty=False)
                self.assertTrue(json.loads(plain))
                self.assertNotIn("\x1b", plain)
                for theme in ("auto", "light", "dark"):
                    self.assertEqual(self.cli(*args, "--theme", theme), plain)

    def test_limiting_findings_keeps_the_notice_and_threshold(self):
        args = DRAFT + ("--theme", "dark", "--max-score", "0")
        report = self.cli(*args, "--top", "0", status=1)
        self.assertNotIn("W004", report)
        self.assertIn("W022", report)
        self.assertIn("W004", self.cli(*args, "--top", "1", status=1))
        self.assertIn("W022", self.cli(*args, text="Dear [Recipient Name],"))

    def test_singular_word_and_line_counts_in_the_terminal(self):
        for domain, sample, unit in (("writing", "Hello", "word"), ("code", "pass", "line")):
            with self.subTest(domain=domain):
                output = self.cli("-", "--domain", domain, text=sample)
                self.assertRegex(SGR.sub("", output), rf"\b1 {unit}\b")

    def test_redaction_survives_terminal_styling(self):
        sample = "sk-" + "mock1234" * 4
        report = self.cli("-", "--domain", "shipping", text=sample)
        self.assertIn("P003", report)
        self.assertIn("[redacted]", SGR.sub("", report))
        self.assertNotIn("mock1234", report)

    def test_narrow_terminal_preserves_line_numbers_and_breaks_between_fields(self):
        report = SGR.sub("", self.cli(*DRAFT, "--max-score", "0", status=1, COLUMNS="32"))
        self.assertIn("Above limit 0", report)
        self.assertIn("L2", report)
        self.assertIn("W004", report)
        self.assertLessEqual(max(map(len, report.splitlines())), 31)

    def test_changed_line_count_and_limit_are_visible_even_with_no_matches(self):
        file = Path("examples/readme-review/edit.md")
        with patch.object(slop_score, "changed_lines", return_value={file.resolve(): {1}}):
            report = self.cli(str(file), "--changed-since", "main", "--max-score", "8")
        plain = SGR.sub("", report)
        self.assertIn("changed", plain)
        self.assertIn("Within limit 8", plain)
        self.assertIn("No matches", plain)

    def test_control_characters_in_filenames_cannot_change_the_terminal(self):
        filename = "café\x1b]0;title\x07\r\nextra.md"
        report = self.cli("-", "--stdin-filename", filename)
        visible = SGR.sub("", report)
        self.assertIn("café", visible)
        self.assertIn("extra.md", visible)
        self.assertNotRegex(visible, r"[\x1b\x07\r]")
        self.assertEqual(visible.count("\n"), self.cli(*DRAFT).count("\n"))


if __name__ == "__main__":
    unittest.main()
