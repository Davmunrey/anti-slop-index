# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Review mocked reports without opening a pull request or running a linter."""
import unittest
from urllib.parse import quote

from scorer import pr_comment, verify

SHA = "fa12345678" * 4
RUFF = verify.explain("ruff", dict(rule="F821", name="undefined-name", line=19, column=7))
OX = verify.explain("oxlint", dict(rule="eslint(no-debugger)", name="no-debugger", line=4, column=2))
REFUSED = dict(file="data.js", tool="oxlint", status="incomplete", findings=[],
               reason="Expected UTF-8 source text.", next_step="Check the encoding and remove binary data.")


def checked(name, *findings):
    return dict(file=name, tool="ruff" if name.endswith(".py") else "oxlint",
                status="findings" if findings else "passed", findings=list(findings))


def report(*files, **counts):
    return {"sha": SHA, "files": files, "unsupported": 0, "removed": 0, "unscanned": 0, **counts}


class ReviewComment(unittest.TestCase):
    def test_summary_is_scoped_to_the_current_revision_and_selected_static_checks(self):
        body = pr_comment.render(report(checked("app.js")), 37)
        self.assertEqual(pr_comment.MARKER, "<!-- anti-slop-review:v1 -->")
        self.assertTrue(body.startswith(pr_comment.MARKER + "\n### Anti-Slop review\n"))
        for part in ("PR #37", SHA[:12], "1 file checked", "0 findings", "selected static checks",
                     "whole files", "outside the diff", "@anti-slop review", "/anti-slop review",
                     "standalone comment", "github-actions[bot]"):
            self.assertIn(part, body)
        self.assertNotIn("#### Findings", body)
        self.assertNotIn("incomplete", body)
        self.assertLess(len(body), 600)

    def test_findings_link_to_the_blob_and_official_rules_without_quoting_the_source(self):
        issue = dict(RUFF, message="private snippet", stderr="private output", help="private suggestion")
        data = report(checked("src/my app.py", issue), checked("app.js", OX))
        body = pr_comment.render(data, 7, "other/example.js")
        for piece in ("2 files checked", "2 findings", "src/my app.py:19:7", "app.js:4:2",
                      f"https://github.com/other/example.js/blob/{SHA}/src/my%20app.py#L19"):
            self.assertIn(piece, body)
        for finding in (RUFF, OX):
            for key in ("problem", "fix", "reference", "rule"):
                self.assertIn(finding[key], body)
        self.assertNotIn("private", body)

    def test_no_green_result_for_empty_refused_or_partial_reviews(self):
        for data, summary in (
                (report(), "No files checked"),
                (report(unsupported=6, removed=1), "6 unsupported · 1 removed"),
                (report(REFUSED), "1 incomplete"),
                (report(checked("app.js"), unscanned=33), "33 skipped")):
            with self.subTest(summary=summary):
                body = pr_comment.render(data, 1)
                self.assertIn(summary, body)
                self.assertNotIn("found no issues", body)
                self.assertNotIn("passed", body)

    def test_incomplete_files_keep_their_reason_action_and_other_findings(self):
        data = report(checked("app.js", OX), REFUSED, unsupported=3, unscanned=4, removed=1)
        body = pr_comment.render(data, 5)
        for part in ("Review incomplete", "1 file checked", "1 finding", "1 incomplete", "4 skipped",
                     "3 unsupported", "1 removed", REFUSED["file"], REFUSED["reason"], REFUSED["next_step"],
                     OX["problem"], OX["fix"], "slop-code verify"):
            self.assertIn(part, body)

    def test_hostile_names_are_single_line_labels_and_cannot_override_the_comment(self):
        name = "src/café #3/``](javascript:alert(1))@someone\n<!-- injected -->\x1b\r\u200b\u202e.py"
        body = pr_comment.render(report(checked(name, RUFF), dict(REFUSED, file=name)), 9)
        self.assertIn(f"/blob/{SHA}/{quote(name)}#L19", body)
        self.assertIn(quote(name, safe="/ +") + ":19:7", body)
        self.assertEqual(body.count("<!--"), 1)
        self.assertEqual(body.count("@"), 1)
        self.assertNotIn("javascript:", body)
        self.assertNotRegex(body, r"[\r\x1b\u200b\u202e]")
        self.assertEqual(body.count("\n"), pr_comment.render(report(checked("app.py", RUFF), REFUSED), 9).count("\n"))

    def test_only_complete_official_urls_and_relative_paths_are_linked(self):
        parser = verify.explain("ruff", dict(rule="invalid-syntax", name="invalid-syntax", line=1, column=3))
        bad = dict(RUFF, reference=RUFF["reference"] + ")[preview](https://evil.invalid")
        for path in ("../file.py", "path//file.py", "/root/file.py"):
            with self.subTest(path=path):
                body = pr_comment.render(report(checked(path, parser, bad)), 42)
                self.assertIn("invalid-syntax", body)
                self.assertIn(parser["fix"], body)
                self.assertNotIn("https://", body)

    def test_caps_count_all_findings_and_incomplete_files_across_the_report(self):
        name = "x" * 5000 + ".py"
        files = [checked(name, *([RUFF] * 11)), checked("main.js", *([OX] * 3))]
        files += [dict(REFUSED, file=f"bad-{n}.js") for n in range(5)]
        body = pr_comment.render(report(*files), 4)
        self.assertIn("14 findings", body)
        self.assertIn("5 incomplete", body)
        self.assertEqual(body.count(RUFF["problem"]), 11)
        self.assertEqual(body.count(OX["problem"]), 1)
        self.assertIn("2 more findings omitted", body)
        self.assertIn("1 incomplete file omitted", body)
        self.assertIn("slop-code verify", body)
        self.assertNotIn(name, body)
        self.assertLess(len(body), 8000)

    def test_truncation_alone_shows_the_local_command(self):
        data = report(checked("a.py", *([RUFF] * 13)))
        body = pr_comment.render(data, 3)
        self.assertIn("1 more finding omitted", body)
        self.assertIn("slop-code verify", body)

    def test_invalid_comment_identifiers_are_rejected(self):
        for sha, number, repo in ((SHA, True, "owner/repo"), (SHA, 0, "owner/repo"),
                                  ("head\n# heading", 5, "owner/repo"), (SHA, 4, "owner/repo)@someone")):
            with self.subTest(sha=sha, number=number, repo=repo), self.assertRaises(ValueError):
                pr_comment.render(report(sha=sha), number, repo)
