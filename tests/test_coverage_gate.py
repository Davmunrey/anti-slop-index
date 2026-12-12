# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
import io
import unittest
from contextlib import redirect_stdout

from check_coverage import check


class CoverageGate(unittest.TestCase):
    def measure(self, **overrides):
        good = dict(covered_lines=100, num_statements=100, covered_branches=100, num_branches=100)
        report = {"meta": {"branch_coverage": True}, "totals": good,
                  "files": {"cli.py": {"summary": dict(good, **overrides)}}}
        with redirect_stdout(io.StringIO()):
            return check(report, {"cli.py", "absent.py"})

    def test_totals_cannot_mask_missing_or_under_tested_files(self):
        missing = "absent.py missing from coverage"
        self.assertEqual(self.measure(covered_lines=91, covered_branches=91), [missing])
        errors = self.measure(covered_lines=90, covered_branches=89)
        self.assertEqual(len(errors), 3)
        self.assertIn("cli.py lines 90/100", errors[1])
        self.assertIn("cli.py branches 89/100", errors[2])

    def test_raw_counts_decide_even_if_display_rounds_to_ninety(self):
        self.assertEqual(len(self.measure(covered_lines=90001, num_statements=100000)), 1)
        self.assertEqual(len(self.measure(covered_lines=89999, num_statements=100000)), 2)
        with self.assertRaisesRegex(ValueError, "--branch"):
            check({"meta": {"branch_coverage": False}}, set())
