# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Verify default explanations in an adopting repository and read-only Actions runs."""
import base64
from copy import deepcopy
import json
import os
import unittest
from unittest.mock import Mock, patch

from scorer import business, change_explain, pr_bot, pr_comment, pr_context, pr_scan, verify

REPO = "example/shop"
SHA = "b" * 40


def report(*files, **options):
    return {"files": list(files), "sha": SHA, "unscanned": 0, "removed": 0, **options}


def checked(*issues, **options):
    return dict(file="price.py", tool="ruff", findings=list(issues),
                status="findings" if issues else "passed", **options)


def issue(scope):
    return verify.explain("ruff", dict(rule="F821", name="undefined-name", line=4, column=1,
                                       scope=scope, message="private snippet"))


class ReviewReasons(unittest.TestCase):
    def outputs(self, data, blocked):
        saved = deepcopy(data)
        comment = pr_comment.render(data, 12, REPO)
        with patch.dict(os.environ, GITHUB_REPOSITORY=REPO):
            summary = "\n".join(pr_bot._summary_rows(data))
        self.assertEqual(saved, data)
        self.assertEqual(blocked, pr_comment.needs_review(data))
        self.assertEqual(blocked, "Automated check blocked" in comment)
        for text in (comment, summary):
            self.assertEqual(text.count("**Why this result**"), 1)
            self.assertNotIn("private", text)
            self.assertNotIn("@team", text)
        return comment, summary

    def test_clean_boundary_edit_explains_the_test_without_inventing_a_bug(self):
        change = change_explain.explain("price.py", "modified",
            "@@ -4 +4 @@\n-return private_total > 50\n+return private_total >= 50")
        for text in self.outputs(report(checked(change=change)), False):
            for part in ("selected static checks", "includes equality", "**Why it matters**",
                         "exact threshold", "one value below", f"/{REPO}/blob/{SHA}/price.py#L4"):
                self.assertIn(part, text)
            self.assertNotIn("approved", text)

    def test_real_scan_falls_back_to_path_guidance_on_a_truncated_patch(self):
        event = dict(state="open", head={"sha": SHA}, base={"sha": "c" * 40}, changed_files=1)
        data = b"package shop\nfunc free(private int) bool {\n return private > 50\n}\n"
        blob = dict(size=len(data), encoding="base64", content=base64.b64encode(data).decode())
        for truncated in (False, True):
            entry = dict(filename="price.go", sha="d" * 40, status="modified", additions=1, deletions=1,
                         patch="@@ -3 +3 @@\n- return private >= 50\n+ return private > 50", truncated=truncated)
            get = Mock(side_effect=[event, [entry], blob, event])
            result = pr_scan.scan(get, 12, expected=SHA, with_context=True)
            for text in self.outputs(result, False):
                self.assertIn("**Why it matters**", text)
                self.assertEqual("exact threshold" in text, not truncated)
                self.assertEqual("Static checks can miss" in text, truncated)
            self.assertEqual(get.call_count, 4)

    def test_tight_preview_keeps_a_whole_reason_and_the_import_paths_that_fit(self):
        change = change_explain.explain("price0.py", "modified",
            "@@ -4 +4 @@\n-return private_total > 50\n+return private_total >= 50")
        files = [dict(checked(change=change), file=f"price{i}.py") for i in range(4)]
        traces = [[dict(file="price0.py"), dict(file=f"views/{n}/cart.py", line=n)] for n in range(1, 4)]
        graph = dict(roots=["price0.py"], scanned=3, eligible=3, traces=traces, omitted=0, limited=False)
        data = report(*files, impact=graph)
        comment, summary = self.outputs(data, False)
        self.assertEqual(comment.count("**Why it matters**"), 3)
        self.assertEqual(summary.count("**Why it matters**"), 4)
        for budget in (1450, 2000):
            with self.subTest(budget=budget), patch.object(pr_comment, "COMMENT_BYTES", budget):
                body, full = self.outputs(data, False)
                self.assertEqual(full, summary)
                self.assertLessEqual(len(body.encode("utf-8")), budget)
                self.assertIn("exact threshold", body)
                self.assertIn("remaining changes", body)
                self.assertEqual(body.count("**Why it matters**"), body.count("**Suggested check**"))
                self.assertIn("File coverage · 4 paths", body)
                self.assertIn("price3.py", body)
                self.assertTrue(body.endswith("`github-actions[bot]`"))
                if budget == 2000:
                    self.assertEqual(body.count("→"), 3)
                else:
                    self.assertIn("of 3 import paths", body)

    def test_findings_report_line_evidence_and_effect_without_claiming_causation(self):
        for scope, reason in (("changed", "on edited lines"), ("context", "outside the edited lines"),
                              ("@team", "could not place")):
            with self.subTest(scope=scope):
                for text in self.outputs(report(checked(issue(scope))), True):
                    self.assertIn(reason, text)
                    self.assertIn("NameError", text)
                    self.assertIn("Check the spelling", text)
        many = [issue("context")] * 15 + [issue("changed"), issue(None)]
        for text in self.outputs(report(checked(*many)), True):
            self.assertIn("1 on edited lines", text)
            self.assertIn("15 outside the edited lines", text)
            self.assertIn("could not place 1", text)

    def test_findings_proven_in_the_base_are_listed_without_blocking(self):
        old = dict(issue("context"), preexisting=True)
        for text in self.outputs(report(checked(old)), False):
            self.assertIn("1 finding on an unchanged line was already in the base version", text)
            self.assertIn("Found before this pull request", text)
            self.assertIn("NameError", text)
            self.assertNotIn("found no issues", text)
        for text in self.outputs(report(checked(old, issue("changed"))), True):
            self.assertIn("Findings require review (1 on edited lines).", text)
            self.assertIn("already in the base version", text)

    def test_explanation_does_not_hide_unavailable_checks_or_turn_advice_into_errors(self):
        for data in (report(), report(checked(), unscanned=1), report(checked(), context={"error": "Stopped."}),
                     report(verify.unavailable("price.py", "Unreadable.", "Check locally."))):
            for text in self.outputs(data, True):
                self.assertIn("missing", text)
                self.assertNotIn("found no issues", text)
        for text in self.outputs(report(checked(issue("changed")), unscanned=1), True):
            self.assertIn("missing", text)
            self.assertIn("on edited lines", text)
        for text in self.outputs(report(checked(advice=[issue("changed")])), False):
            self.assertIn("Suggestions need confirmation", text)
            self.assertNotIn("found no issues", text)

    def test_dropping_an_example_needs_review_even_when_the_remaining_case_passes(self):
        path = business.MANIFEST
        cases = [dict(file="price.py", function="private_fee", args=[n], expected=n + 1) for n in (0, 1)]
        base = {path: json.dumps(dict(version=1, cases=cases)).encode(),
                "price.py": b"def private_fee(n): return n + 1\n"}
        for removed, proposed in ((0, cases[::-1]), (1, cases[:1])):
            with self.subTest(removed=removed):
                head = {**base, path: json.dumps(dict(version=1, cases=proposed)).encode()}
                item = verify.review_bytes(path, head[path])
                context = {}
                pr_context._examples(dict, head, base, {path: item}, context)
                self.assertEqual((context["removed_examples"], context["examples"]), (removed, len(proposed)))
                data = report(item, context=context)
                for text in self.outputs(data, False):
                    self.assertEqual("found no issues" in text, not removed)
                    self.assertEqual("future checks" in text, bool(removed))
                    self.assertEqual("manual review" in text, bool(removed))
                for question in ("coverage", "explain", "tests"):
                    body = pr_comment.render(data, 12, REPO, question=question)
                    self.assertEqual("Manual review required" in body, bool(removed))
                    self.assertEqual("Replay the removed inputs" in body, bool(removed))

    def test_manual_review_includes_deleted_paths_and_limited_scope(self):
        deleted = dict(file="old.py", tool="deletion", status="removed", findings=[])
        for data in (report(deleted, removed=1), report(checked(), deleted, removed=1),
                     report(checked(level="text")), report(checked(), context={"sampled": True}),
                     report(checked(), context={"unparsed": ["old.py"]})):
            for text in self.outputs(data, False):
                self.assertIn("manual review", text)
                self.assertNotIn("found no issues", text)

    def test_constructor_warning_preserves_the_rule_and_explains_what_to_check(self):
        warning = verify.explain("oxlint", dict(rule="react(no-this-in-sfc)", name="no-this-in-sfc",
                                                 line=2, column=3, scope="changed"))
        item = dict(checked(warning), file="cache.js", tool="oxlint")
        for text in self.outputs(report(item), True):
            self.assertIn("react(no-this-in-sfc)", text)
            self.assertIn("constructor", text)
            self.assertIn("props", text)
