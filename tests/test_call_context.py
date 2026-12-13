# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Verify calls between changed files and unchanged neighbors without imports."""
import unittest

from scorer.verify_calls import MAX_MODULE, PythonCalls

OLD = b"def subtotal(price, discount): pass"
NEW = b"# Prices in cents.\ndef subtotal(price, *, discount): pass"
CALL = b"from pricing import subtotal as charge\namount = charge(200, 15)"


def reviewed(files):
    checker = PythonCalls()
    reports = []
    for path, data in files.items():
        checker.add(path, data)
        checker.changes[path] = checker.lines(path)
        reports.append(dict(file=path, status="passed", findings=[]))
    checker.finish(reports)
    return checker, reports


class CallContext(unittest.TestCase):
    def test_changed_call_to_unchanged_function_links_to_the_definition(self):
        checker, reports = reviewed({"run.py": CALL + b"\ncharge(1, discount=0)"})
        self.assertEqual(checker.compare_context(reports, {"src/pricing.py": NEW}, {}), 2)
        self.assertEqual(set(checker.files), {"run.py"})
        report, = reports
        self.assertEqual((report["status"], report["calls_checked"]), ("findings", 2))
        issue, = report["findings"]
        self.assertEqual((issue["scope"], issue["line"], issue["column"]), ("changed", 2, 10))
        self.assertEqual(issue["definition"], dict(file="src/pricing.py", line=2))

    def test_changed_signature_links_to_a_previously_valid_unchanged_caller(self):
        path = "pkg/pricing.py"
        for changed, expected in (({2}, "changed"), (set(), "unknown"), (None, "unknown")):
            with self.subTest(changed=changed):
                checker, reports = reviewed({path: NEW})
                self.assertEqual(checker.lines(path), {2})
                checker.changes[path] = changed
                caller = "from . import pricing as costs\n\nñ = costs.subtotal(200, 15)".encode()
                self.assertEqual(checker.compare_context(reports, {"pkg/app.py": caller}, {path: OLD}), 1)
                report, = reports
                issue, = report["findings"]
                self.assertEqual((report["status"], report["calls_checked"]), ("findings", 1))
                self.assertEqual((issue["scope"], issue["line"], issue["column"]), (expected, 2, 1))
                self.assertEqual(issue["rule"], "PY-CALL001")
                self.assertEqual(issue["caller"], dict(file="pkg/app.py", line=3, column=5))
                self.assertNotIn("definition", issue)
                self.assertIn("existing call", issue["problem"])
                self.assertIn("caller", issue["fix"])
                for private in ("costs", "subtotal", "200", "discount"):
                    self.assertNotIn(private, issue["problem"] + issue["fix"])

    def test_no_blame_without_evidence_of_a_regression(self):
        for previous in (None, NEW, b"", b"def bad(", b"def subtotal(price): pass",
                         b"@wrap\ndef subtotal(*args): pass", OLD + b"\nsubtotal = something"):
            with self.subTest(previous=previous):
                checker, reports = reviewed({"pricing.py": NEW})
                prior = {"unrelated.py": OLD}
                if previous is not None:
                    prior["pricing.py"] = previous
                self.assertEqual(checker.compare_context(reports, {"run.py": CALL}, prior), 0)
                self.assertEqual(reports[0]["status"], "passed")
                self.assertFalse(reports[0]["findings"])

    def test_compatible_changes_are_counted_and_dynamic_calls_are_ignored(self):
        new = b"def subtotal(price, discount, tax=0): pass"
        checker, reports = reviewed({"pricing.py": new})
        modules = {"run.py": CALL + b"\nsession.cart.amount = charge(*values)\ncharge(**options)",
                   "other.py": CALL + b"\ncharge = override", "notes.txt": CALL, "broken.py": b"def bad("}
        self.assertEqual(checker.compare_context(reports, modules, {"pricing.py": OLD}), 1)
        self.assertEqual(reports[0]["status"], "passed")
        self.assertEqual(reports[0]["calls_checked"], 1)

    def test_both_directions_skip_ambiguous_names_including_unreadable_neighbors(self):
        for collision in ("pricing/__init__.py", "src/pricing.py"):
            with self.subTest(collision=collision):
                checker, reports = reviewed({"run.py": CALL})
                self.assertEqual(checker.compare_context(reports, {"pricing.py": NEW, collision: b"bad("}, {}), 0)
                checker, reports = reviewed({"pricing.py": NEW})
                neighbors = {"run.py": CALL, collision: OLD}
                self.assertEqual(checker.compare_context(reports, neighbors, {"pricing.py": OLD}), 0)

    def test_changed_pairs_are_not_checked_twice_and_existing_errors_survive(self):
        checker, reports = reviewed({"run.py": CALL, "pricing.py": NEW, "other.py": b"def invalid("})
        self.assertEqual(len(reports[0]["findings"]), 1)
        reports[1].update(status="incomplete", findings=[dict(rule="existing")])
        neighbors = {"run.py": CALL, "pricing.py": NEW, "shop.py": CALL, "other.py": CALL}
        self.assertEqual(checker.compare_context(reports, neighbors, {"pricing.py": OLD}), 1)
        self.assertEqual(reports[0]["calls_checked"], 1)
        self.assertEqual(len(reports[0]["findings"]), 1)
        self.assertEqual(reports[1]["status"], "incomplete")
        self.assertEqual([i["rule"] for i in reports[1]["findings"]], ["existing", "PY-CALL001"])

    def test_prior_and_neighbors_share_the_remaining_review_budget(self):
        checker, reports = reviewed({"pricing.py": NEW})
        checker.remaining = len(OLD) + len(CALL)
        neighbors = {"huge.py": CALL + b" " * MAX_MODULE, "one.py": CALL, "two.py": CALL}
        self.assertEqual(checker.compare_context(reports, neighbors, {"pricing.py": OLD}), 1)
        self.assertEqual(checker.remaining, 0)
        self.assertEqual(reports[0]["findings"][0]["caller"]["file"], "one.py")
