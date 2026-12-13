# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Exercise advice from a reviewed Python blob through the comment, summary and CLI."""
import base64
import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import Mock, patch

from scorer import pr_bot, pr_comment, pr_scan, verify

SHA = "a" * 40
FIRST = "def has_indent(text): return text[0].isspace()"
SOURCE = "".join(f"def rate{i}(done, total): return 100 * done // total\n" for i in range(4)) + FIRST + "\n"


def scan(source=SOURCE, **changes):
    head = {"state": "open", "head": {"sha": SHA}, "changed_files": 1}
    entry = {"filename": "quotes.py", "status": "modified", "sha": "b" * 40, "additions": 1, "deletions": 1,
             "patch": "@@ -5 +5 @@\n-def has_indent(text): return False\n+" + FIRST}
    entry.update(changes)
    blob = {"encoding": "base64", "content": base64.b64encode(source.encode()).decode("ascii")}
    read = Mock(side_effect=[head, [entry], blob, head])
    with patch.object(verify, "check_python", return_value=[]):
        return pr_scan.scan(read, 2)


class BoundaryAdvice(unittest.TestCase):
    def test_changed_case_precedes_four_context_suggestions_and_links_to_the_head(self):
        report = scan()
        self.assertFalse(pr_comment.needs_review(report))
        link = f"[`quotes.py:5:30`](https://github.com/shop/demo/blob/{SHA}/quotes.py#L5)"
        with patch.dict(os.environ, GITHUB_REPOSITORY="shop/demo"):
            summary = "\n".join(pr_bot._summary_rows(report))
        for question in (None, "tests"):
            body = pr_comment.render(report, 2, "shop/demo", question=question)
            self.assertIn("0 findings · 5 suggestions", body)
            self.assertNotIn("found no issues", body)
            self.assertEqual(body.count("PY-ZERO001"), 3)
            self.assertIn("all 5 suggestions", body)
            for text in (body, summary):
                self.assertIn(link + " · On changed lines · `PY-INDEX001`", text)
                self.assertIn("Elsewhere in the file", text)
                self.assertEqual(text.count("Test an empty input."), 1)
                self.assertLess(text.index("PY-INDEX001"), text.index("PY-ZERO001"))
                self.assertNotIn("has_indent", text)
        self.assertEqual(summary.count("PY-ZERO001"), 4)
        self.assertLess(body.index("PY-INDEX001"), body.index("Checks cover whole files"))

    def test_incomplete_diff_never_claims_an_added_line(self):
        for changes in ({"truncated": True}, {"additions": 2}, {"patch": None}):
            body = pr_comment.render(scan(**changes), 9)
            self.assertIn("Diff unavailable or incomplete", body)
            self.assertNotIn("On changed lines", body)
            self.assertNotIn("Elsewhere in the file", body)

    def test_preview_and_scan_limits_stay_separate(self):
        source = "".join(f"def f{i}(text): return text[0].isalpha()\n" for i in range(11))
        report = scan(source, status="added", patch=None)
        body = pr_comment.render(report, 4)
        self.assertEqual(body.count("On changed lines"), 4)
        self.assertIn("all 10 suggestions", body)
        self.assertIn("Python boundary checks limited", body)
        self.assertIn("Manual review required", body)
        self.assertFalse(pr_comment.needs_review(report))
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "summary.md"
            with patch.dict(os.environ, GITHUB_STEP_SUMMARY=str(path), GITHUB_REPOSITORY="shop/demo"):
                pr_bot.write_summary(report)
            summary = path.read_text(encoding="utf-8")
        self.assertIn("Python boundary checks limited", summary)
        self.assertEqual(summary.count("PY-INDEX001"), 10)
        self.assertIn("quotes.py#L10", summary)
        self.assertNotIn("quotes.py#L11", summary)

    def test_cli_retains_every_location_without_the_comment_preview_limit(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(verify, "check_python", return_value=[]):
            path = Path(folder) / "quotes.py"
            path.write_text(SOURCE, encoding="utf-8")
            with redirect_stdout(io.StringIO()) as output:
                self.assertEqual(verify.main([str(path)]), 0)
            with redirect_stdout(io.StringIO()) as raw:
                self.assertEqual(verify.main(["--json", str(path)]), 0)
        text = output.getvalue()
        self.assertIn(f'{json.dumps(str(path))}:5:30  PY-INDEX001', text)
        self.assertIn("Test an empty input.", text)
        self.assertIn("Non-blocking suggestions · 5", text)
        self.assertEqual(text.count("PY-ZERO001"), 4)
        data = json.loads(raw.getvalue())
        self.assertEqual((data["advice_count"], data["finding_count"]), (5, 0))
        self.assertEqual([a["line"] for a in data["files"][0]["advice"]], [1, 2, 3, 4, 5])
