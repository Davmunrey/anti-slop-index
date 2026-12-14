# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Review mocked reports without opening a pull request or running a linter."""
import unittest
from unittest.mock import patch
from urllib.parse import quote

from scorer import pr_comment, verify

SHA = "fa12345678" * 4
RUFF = verify.explain("ruff", dict(rule="F821", name="undefined-name", line=19, column=7))
OX = verify.explain("oxlint", dict(rule="eslint(no-debugger)", name="no-debugger", line=4, column=2))
REMOVED = dict(file="old.txt", tool="deletion", status="removed", findings=[])
REFUSED = dict(file="data.js", tool="oxlint", status="incomplete", findings=[],
               reason="Expected UTF-8 source text.", next_step="Check the encoding and remove binary data.")


def checked(name, *findings):
    return dict(file=name, tool="ruff" if name.endswith(".py") else "oxlint",
                status="findings" if findings else "passed", findings=list(findings))


def report(*files, **counts):
    return {"sha": SHA, "files": files, "removed": 0, "unscanned": 0, **counts}


class ReviewComment(unittest.TestCase):
    def test_questions_preserve_the_scan_and_prioritize_findings_in_the_diff(self):
        issues = report(checked("outside.py", RUFF),
                        checked("app.js", dict(OX, scope="changed", message="private snippet")))
        original = pr_comment.render(issues, 9)
        answer = pr_comment.render(issues, 9, question="explain")
        self.assertIn("What should I address first?", answer)
        self.assertLess(answer.index("app.js:4:2"), answer.index("outside.py:19:7"))
        self.assertIn("Automated check blocked", answer)
        self.assertIn("File coverage", answer)
        self.assertNotIn("private", answer)
        self.assertEqual(original, pr_comment.render(issues, 9))
        clean = report(checked("ok.js"))
        self.assertIn("No blocking finding", pr_comment.render(clean, 9, question="explain"))
        self.assertIn("lacks evidence", pr_comment.render(report(REFUSED), 9, question="explain"))
        self.assertNotIn("@someone", pr_comment.render(issues, 9, question="explain @someone"))

    def test_test_plan_uses_case_ids_and_keeps_raw_values_out(self):
        changed = dict(checked("@private.py"), change=dict(summary="Changed", check="Test the boundary."))
        outcomes = [dict(case=n, result=result) for n, result in enumerate(("match", "mismatch", "unknown"), 1)]
        context = dict(base_examples=outcomes, removed_examples=1)
        data = report(changed, context=context)
        text = pr_comment.render(data, 4, question="tests")
        self.assertIn("Reproduce base cases 2, 3", text)
        self.assertIn("Replay the removed inputs", text)
        self.assertIn("Test the boundary.", text.split("<summary>What changed · 1 file</summary>")[0])
        self.assertNotIn("@private", text)
        context["base_examples"] = outcomes[:1]
        self.assertIn("neighboring input", pr_comment.render(data, 4, question="tests"))
        self.assertIn("No base examples", pr_comment.render(report(changed), 4, question="tests"))

    def test_coverage_answer_is_bounded_and_distinguishes_unread_paths(self):
        data = report(REMOVED, REFUSED, dict(checked("a.md"), level="text"),
                      dict(checked("app.js"), calls_limited=True), dict(checked("last.js"), duplicates_limited=True),
                      checked("ok.py"), removed=1, unscanned=2, context=dict(sampled=True))
        text = pr_comment.render(data, 5, question="coverage")
        self.assertIn("5 paths with limited checks", text)
        self.assertIn("2 paths outside the scan", text)
        self.assertIn("only partly checked", text)
        self.assertNotIn("last.js", text.split("Context was sampled")[0])
        self.assertIn("last.js", text)
        self.assertIn("0 paths with limited checks", pr_comment.render(report(checked("a.py")), 5, question="coverage"))

    def test_change_preview_prefers_code_and_links_specific_edits(self):
        lead = dict(summary="The comparison now includes equality.", check="Test the boundary.",
                    line=13, added=1, removed=1)
        changed = dict(summary="Changed a source file.", check="Test a normal input.")
        files = [dict(checked("docs.md"), change={"summary": "Changed documentation.", "check": "Check links."}),
                 dict(checked("file.ts"), change=changed), dict(checked("price.py"), change=lead),
                 dict(checked("cart.py"), change=changed)]
        body = pr_comment.render(report(*files), 41)
        preview = body.split("<summary>What changed · 4 files</summary>")[1].split("</details>")[0]
        self.assertIn(f"/blob/{SHA}/price.py#L13", preview)
        self.assertIn("(+1/-1)", preview)
        self.assertIn(lead["summary"], preview)
        self.assertIn(lead["check"], preview)
        self.assertLess(preview.index("price.py"), preview.index("file.ts"))
        self.assertEqual(preview.count("Suggested check"), 3)
        self.assertNotIn("docs.md", preview)
        self.assertIn("Actions summary", preview)
        self.assertIn("docs.md", body)

    def test_tight_comment_budget_preserves_findings_and_footer_before_preview(self):
        lead = dict(summary="x" * 300, check="y" * 300)
        item = dict(checked("file.py", RUFF), change=lead)
        with patch.object(pr_comment, "COMMENT_BYTES", 1400):
            body = pr_comment.render(report(item), 22)
        self.assertLessEqual(len(body.encode("utf-8")), 1400)
        self.assertNotIn("What changed", body)
        self.assertIn("F821", body)
        self.assertIn("File coverage", body)
        self.assertIn("Automated check blocked", body)

    def test_explanation_and_suggestion_do_not_turn_a_clean_review_into_a_finding(self):
        item = dict(checked("app.js"), advice=[OX],
                    change=dict(summary="Changed a source file.", check="Review the caller."))
        data = report(item)
        body = pr_comment.render(data, 4)
        self.assertIn("Suggestions (non-blocking)", body)
        self.assertIn("Review the caller.", body)
        self.assertIn("0 findings", body)
        self.assertFalse(pr_comment.needs_review(data))

    def test_summary_is_scoped_to_the_current_revision_and_selected_static_checks(self):
        body = pr_comment.render(report(checked("app.js")), 37)
        self.assertEqual(pr_comment.MARKER, "<!-- anti-slop-review:v1 -->")
        self.assertTrue(body.startswith(pr_comment.MARKER + "\n### Anti-Slop review\n"))
        for part in ("PR #37", SHA[:12], "1 file checked", "0 findings", "selected static checks",
                     "whole files", "outside the diff", "@anti-slop review", "/anti-slop review",
                     "standalone comment", "github-actions[bot]"):
            self.assertIn(part, body)
        self.assertNotIn("#### ", body)
        self.assertNotIn("incomplete", body)
        self.assertNotIn("Manual review required", body)
        self.assertNotIn("Automated check blocked", body)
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

    def test_changed_lines_come_first_across_files_with_stable_order_within_sections(self):
        data = report(checked("first.py", dict(RUFF, scope="unknown"),
                              dict(RUFF, scope="context", line=20), dict(RUFF, scope="changed", line=30)),
                      checked("second.js", dict(OX, scope="context"), dict(OX, scope="changed", line=9)))
        body = pr_comment.render(data, 7)
        self.assertIn("5 findings", body)
        self.assertIn("may predate this PR", body)
        expected = ["#### On changed lines", "first.py:30:7", "second.js:9:2",
                    "#### Elsewhere in the file", "first.py:20:7", "second.js:4:2",
                    "#### Diff unavailable or incomplete", "first.py:19:7"]
        offsets = [body.index(text) for text in expected]
        self.assertEqual(offsets, sorted(offsets))
        self.assertEqual(body.count("#### "), 3)
        self.assertEqual(body.count(OX["reference"]), 2)

    def test_missing_or_unrecognized_scope_never_claims_a_line_was_changed(self):
        data = report(checked("file.py", RUFF, dict(RUFF, scope=None),
                              dict(RUFF, scope="### @someone")))
        body = pr_comment.render(data, 8)
        self.assertNotIn("#### On changed lines", body)
        self.assertNotIn("#### Elsewhere", body)
        self.assertNotIn("@someone", body)
        self.assertEqual(body.count("#### Diff unavailable"), 1)
        self.assertEqual(body.count(RUFF["problem"]), 3)

    def test_one_global_limit_applies_after_prioritizing_the_changed_lines(self):
        data = report(checked("context.py", *([dict(RUFF, scope="context")] * 12)),
                      checked("missing.py", RUFF), checked("last.js", dict(OX, scope="changed")))
        body = pr_comment.render(data, 7)
        self.assertIn("14 findings", body)
        self.assertIn("2 more findings omitted", body)
        self.assertLess(body.index("last.js:4:2"), body.index("context.py:19:7"))
        self.assertEqual(body.count(RUFF["problem"]), 11)
        self.assertEqual(body.count(OX["problem"]), 1)
        self.assertNotIn("#### Diff unavailable", body)
        self.assertIn("slop-code verify", body)

    def test_no_green_result_for_empty_refused_or_partial_reviews(self):
        for data, summary in (
                (report(), "No files checked"),
                (report(REMOVED, removed=1), "0 files checked · 0 findings · 1 removed"),
                (report(REFUSED), "1 incomplete"),
                (report(checked("app.js"), unscanned=33), "33 skipped")):
            with self.subTest(summary=summary):
                body = pr_comment.render(data, 1)
                self.assertIn(summary, body)
                self.assertNotIn("found no issues", body)
                self.assertNotIn("passed", body)
                if data["removed"]:
                    self.assertIn("Manual review required", body)
                    self.assertNotIn("Automated check blocked", body)
                else:
                    self.assertIn("Automated check blocked", body)

    def test_manual_review_of_text_and_deletions_does_not_block_clean_results(self):
        markdown = verify.review_bytes("README.md", b"# Setup\n")
        for data in (report(markdown), report(checked("app.js"), REMOVED, removed=1),
                     report(markdown, REMOVED, removed=1)):
            with self.subTest(files=data["files"]):
                body = pr_comment.render(data, 7)
                self.assertFalse(pr_comment.needs_review(data))
                self.assertNotIn("Automated check blocked", body)
                self.assertNotIn("found no issues", body)
                self.assertIn("Manual review required before merging", body)
                self.assertEqual("references to removed files" in body, bool(data["removed"]))
                self.assertEqual("Verify syntax and meaning manually" in body, markdown in data["files"])

    def test_manual_checks_remain_visible_when_other_results_block_the_review(self):
        text = verify.review_bytes("README.md", b"# Setup\n")
        for blocked in (checked("app.py", RUFF), REFUSED,
                        verify.review_bytes("binary.dat", b"\x00"), dict(REFUSED, level="partial")):
            with self.subTest(blocked=blocked):
                data = report(text, REMOVED, blocked, removed=1)
                body = pr_comment.render(data, 7)
                self.assertTrue(pr_comment.needs_review(data))
                self.assertIn("Automated check blocked", body)
                self.assertIn("rerun the review before merging", body)
                self.assertIn("Manual review required", body)
                self.assertIn("Verify syntax and meaning manually", body)
                self.assertIn("references to removed files", body)

    def test_incomplete_files_keep_their_reason_action_and_other_findings(self):
        data = report(checked("app.js", OX), REFUSED, REMOVED, unscanned=4, removed=1)
        body = pr_comment.render(data, 5)
        for part in ("Review incomplete", "1 file checked", "1 finding", "1 incomplete", "4 skipped",
                     "deletion", "1 removed", REFUSED["file"], REFUSED["reason"], REFUSED["next_step"],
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

    def test_inventory_lists_paths_and_the_actual_check_including_extensionless_and_deleted(self):
        data = report(dict(checked("Makefile"), tool="Text checks", level="text"),
                      dict(checked("LOCKFILE"), tool="Text checks", level="text"),
                      dict(checked("settings.json"), tool="JSON syntax"),
                      dict(checked("sales.svg"), tool="SVG chart checks"), REMOVED, removed=1)
        body = pr_comment.render(data, 7)
        self.assertIn("4 files checked · 0 findings · 1 removed", body)
        self.assertIn("Basic text checks** · 2 files", body)
        self.assertIn("Manual review required", body)
        self.assertNotIn("Automated check blocked", body)
        self.assertNotIn("unsupported", body)
        inventory = body.split("<details>")[1].split("</details>")[0]
        self.assertIn("File coverage · 5 paths", inventory)
        for f in data["files"]:
            self.assertIn(f"`{f['file']}` | `{f['tool']}` |", inventory)
        self.assertIn("`deletion` | Removed", inventory)

    def test_limited_checks_are_distinct_from_full_checks_even_with_zero_findings(self):
        for level, label in (("text", "Basic text checks"), ("binary", "Binary metadata only"),
                             ("partial", "Partial check")):
            with self.subTest(level=level):
                body = pr_comment.render(report(dict(checked("asset"), tool="metadata", level=level)), 2)
                self.assertIn(label + "** · 1 file", body)
                self.assertIn("manually", body)
                self.assertIn("Manual review required", body)
                for phrase in ("whole files", "found no issues", "approved"):
                    self.assertNotIn(phrase, body)

    def test_partial_results_keep_the_findings_and_all_follow_up_in_the_inventory(self):
        files = [dict(REFUSED, file=f"large-{n}", level="partial", tool="Stream review",
                      reason=f"Read stopped at byte {n}.", next_step=f"Retry file {n}.") for n in range(6)]
        files[-1]["findings"] = [RUFF]
        body = pr_comment.render(report(*files), 3)
        self.assertIn("0 files checked · 1 finding · 6 incomplete", body)
        self.assertIn("Partial check** · 6 files", body)
        self.assertIn("large-5:19:7", body)
        inventory = body.split("<details>")[1].split("</details>")[0]
        for f in files:
            self.assertIn(f["reason"], inventory)
            self.assertIn(f["next_step"], inventory)
        self.assertIn("Automated check blocked", body.split("<details>")[0])

    def test_preview_stops_after_forty_rows_and_counts_even_hidden_findings(self):
        files = [checked(f"src/{n}.py") for n in range(3000)]
        files[-1] = checked("src/end.py", RUFF)
        body = pr_comment.render(report(*files), 44)
        self.assertIn("3000 files checked · 1 finding", body)
        self.assertIn("src/end.py:19:7", body)
        self.assertIn("Showing 40 of 3000 paths", body)
        self.assertIn("Actions summary", body)
        self.assertIn("src/39.py", body)
        self.assertNotIn("src/40.py", body)
        self.assertIn("Automated check blocked", body)

    def test_long_untrusted_fields_cannot_break_the_table_or_hide_the_footer(self):
        hostile = ("`|\n</details>@other\u200b" * 1000)
        files = [dict(REFUSED, file=hostile + str(n), reason=hostile, next_step=hostile,
                      tool=hostile, source="private text") for n in range(41)]
        issue = dict(RUFF, rule=hostile, problem=hostile, fix=hostile,
                     reference="https://docs.astral.sh/ruff/rules/" + "a" * 250 + "/")
        files.append(checked("x" * 500 + ".py", *([issue] * 12)))
        body = pr_comment.render(report(*files), 22)
        self.assertLessEqual(len(body.encode("utf-8")), 55_000)
        self.assertEqual(body.count("</details>"), 1)
        for piece in ("@other", "private text", "\u200b"):
            self.assertNotIn(piece, body)
        for line in body.splitlines():
            if line.startswith("|"):
                self.assertEqual(line.count("|"), 4)
        # The verdict leads the comment, before any text that a file name or finding controls.
        self.assertIn("Automated check blocked", body.split("<details>")[0])
        self.assertLess(body.index("Automated check blocked"), body.index("**Why this result**"))
        self.assertTrue(body.split("\n")[5].startswith("**Automated check blocked.**"))
        self.assertTrue(body.endswith("`github-actions[bot]`"))

    def test_invalid_coordinates_and_counts_cannot_inject_markdown(self):
        for data in (report(unscanned="1\\n###"), report(removed=-1),
                     report(checked("tool.py", dict(RUFF, column="@someone")))):
            with self.subTest(data=data), self.assertRaises(ValueError):
                pr_comment.render(data, 1)

    def test_invalid_comment_identifiers_are_rejected(self):
        for sha, number, repo in ((SHA, True, "owner/repo"), (SHA, 0, "owner/repo"),
                                  ("head\n# heading", 5, "owner/repo"), (SHA, 4, "owner/repo)@someone")):
            with self.subTest(sha=sha, number=number, repo=repo), self.assertRaises(ValueError):
                pr_comment.render(report(sha=sha), number, repo)
