# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Verify the frozen JS case counts and how the runner scores suggestions."""
import runpy
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / "evals/results/2026-12-13-js-flow/check.py"
with patch.object(sys, "path", sys.path.copy()):
    ENGINE = runpy.run_path(str(SCRIPT))


class FlowEvaluation(unittest.TestCase):
    def test_digest_and_inputs(self):
        run = ENGINE["run"]
        with patch.object(ENGINE["verify"], "inspect_types", return_value=None), self.assertRaises(ValueError):
            run("cases.json")
        with patch.dict(run.__globals__, DIGESTS={"cases.json": "bad"}), self.assertRaises(ValueError):
            run("cases.json")
        with patch.object(ENGINE["verify"], "inspect_types", return_value=("tree", [])), \
                patch.dict(run.__globals__, review=lambda ext, text: set()):
            for name in ENGINE["DIGESTS"]:
                groups = run(name)
                for counts in groups.values():
                    self.assertEqual(len(counts["misses"]), 12)
                    self.assertEqual(counts["valid"], 8)
                    self.assertFalse(counts["hits"])

    def test_reject_incomplete_and_ignore_unrelated_lint(self):
        review = ENGINE["review"]
        report = {"status": "incomplete", "findings": []}
        with patch.object(ENGINE["verify"], "check_input", return_value=report), \
                patch.object(ENGINE["verify"], "ReviewInputs"):
            with self.assertRaises(ValueError):
                review("js", "example")
            report.update(status="passed", advice=[{"rule": "OTHER", "line": 2}, {"rule": "JS-LOOKUP001", "line": 1}])
            self.assertEqual(review("js", "example"), {("JS-LOOKUP001", 1)})

    def test_correct_line_required_and_fixes_disqualify(self):
        run = ENGINE["run"]
        with patch.object(ENGINE["verify"], "inspect_types", return_value=("tree", [])), \
                patch.dict(run.__globals__, review=lambda ext, text: {("JS-ASYNC001", 500)}):
            for counts in run("reserved.json").values():
                self.assertEqual(len(counts["misses"]), 12)
                self.assertEqual(len(counts["other"]), 12)
                self.assertEqual(len(counts["fixes"]), 12)
                self.assertEqual(len(counts["controls"]), 8)
