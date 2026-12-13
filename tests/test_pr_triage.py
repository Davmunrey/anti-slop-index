# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Check that a repeated rule cannot bury unrelated evidence within a diff section."""
from copy import deepcopy
import unittest

from scorer import behavior_trace, pr_bot, pr_comment

SHA = "a" * 40


def issue(rule, line=1, scope="changed"):
    return dict(rule=rule, line=line, column=1, scope=scope, problem="Review.", fix="Check.")


def result(name, findings=(), advice=()):
    return dict(file=name, tool="ruff", findings=list(findings), advice=list(advice),
                status="findings" if findings else "passed")


def report(*files):
    return dict(sha=SHA, files=files, unscanned=0, removed=0)


class ReviewTriage(unittest.TestCase):
    def test_existing_assertion_regression_after_repeated_lint_has_a_linked_test_plan(self):
        noise = result("old.py", [issue("F401", line) for line in range(1, 21)])
        pricing = result("price.py")
        tests = {"tests/test_price.py": b"from price import free\ndef test_order():\n    assert free(5000)\n"}
        old = {"price.py": b"def free(cents): return cents >= 5000\n"}
        new = {"price.py": b"def free(cents): return cents > 5000\n"}
        self.assertEqual(behavior_trace.check_regressions([pricing], tests, old, new), 1)
        pricing["findings"][0]["scope"] = "changed"
        data = report(noise, pricing)
        saved = deepcopy(data)
        link = f"https://github.com/shop/demo/blob/{SHA}/tests/test_price.py#L3"
        for question in (None, "explain", "tests"):
            body = pr_comment.render(data, 7, "shop/demo", question=question)
            self.assertLess(body.index("LOGIC002"), body.index("F401"))
            self.assertIn("9 more findings omitted", body)
            self.assertIn(link, body)
            self.assertNotIn("5000", body)
            self.assertNotIn("free(", body)
            if question == "tests":
                answer = body.split("Checks cover whole files")[0]
                self.assertIn(link, answer)
                self.assertIn("predict", answer)
        summary = "\n".join(pr_bot._summary_rows(data))
        self.assertLess(summary.index("LOGIC002"), summary.index("F401"))
        self.assertEqual(summary.count("F401"), 20)
        self.assertEqual(summary.count("LOGIC002"), 1)
        self.assertEqual(saved, data)

    def test_priority_survives_more_distinct_rules_than_slots_but_never_skips_changed_lines(self):
        other = result("context.py", [issue("LOGIC002", scope="context")])
        files = [result("first.py", [issue(f"F{n}") for n in range(30)]),
                 result("last.py", [issue("LOGIC001")] * 16 + [issue("SECRET001"), issue("S105")])]
        body = pr_comment.render(report(other, *files), 7)
        self.assertNotIn("LOGIC002", body)
        for rule in ("LOGIC001", "SECRET001", "S105"):
            self.assertLess(body.index(rule), body.index("F0"))
            self.assertEqual(body.count(rule), 1)
        self.assertEqual(body.count("**Fix**"), 12)
        full = list(pr_comment._prioritized([other, *files]))
        self.assertEqual(len(full), 49)
        self.assertEqual(full[-1][1], "context.py")

    def test_advice_preview_shows_distinct_rules_before_repeats_and_keeps_scope(self):
        advice = [issue("PY-ZERO001", line) for line in range(1, 11)]
        extra = [issue(rule) for rule in ("DUP001", "PY-INDEX001", "PY-PRECISION001")]
        data = report(result("prior.py", advice=[issue("QUALITY004", scope="context")]),
                      result("ratios.py", advice=advice), result("remaining.py", advice=extra))
        self.assertFalse(pr_comment.needs_review(data))
        for question in (None, "tests"):
            body = pr_comment.render(data, 7, question=question)
            self.assertIn("0 findings · 14 suggestions", body)
            self.assertNotIn("QUALITY004", body)
            for item in [advice[0], *extra]:
                self.assertEqual(body.count(item["rule"]), 1)
        summary = "\n".join(pr_bot._summary_rows(data))
        self.assertEqual(summary.count("PY-ZERO001"), 10)
        self.assertLess(summary.index("PY-PRECISION001"), summary.index("ratios.py:2:1"))
        self.assertGreater(summary.index("QUALITY004"), summary.index("ratios.py:10:1"))

    def test_test_plan_deduplicates_test_lines_and_prefers_changed_sites(self):
        def regression(line, scope):
            test = dict(file="tests/@team #one.py", line=line, column=4)
            return dict(issue("LOGIC002", scope=scope), test=test, message="private")

        records = [regression(5, "context")] + [regression(i, "changed") for i in (2, 2, 3, 4)]
        changes = [dict(result(f"doc{x}.md"), change=dict(check="Check links.", summary="Edited.")) for x in range(5)]
        answer = pr_comment.render(report(*changes, result("price.py", records)), 7,
                                   question="tests").split("Checks cover whole files")[0]
        for line in (2, 3, 4):
            self.assertEqual(answer.count(f"tests/%40team%20%23one.py#L{line}"), 1)
        for omitted in ("Check links.", "private", "@team", "#L5"):
            self.assertNotIn(omitted, answer)

    def test_without_traced_assertions_a_specific_code_change_beats_generic_documents(self):
        docs = [dict(result(f"d{x}.md"), change=dict(check="Check links.", summary="Edited.")) for x in range(8)]
        concrete = dict(result("shipping.js"), change=dict(check="Test the threshold.", summary="Edit.", line=8))
        answer = pr_comment.render(report(*docs, concrete), 7, question="tests").split("Checks cover whole files")[0]
        self.assertLess(answer.index("Test the threshold."), answer.index("Check links."))
