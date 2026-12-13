# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Keep evidence, advice, unavailable checks and the policy gap separate."""
import io
import os
import runpy
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import Mock, patch

SCRIPT = Path(__file__).resolve().parents[1] / "evals/results/2026-12-13-mixed-review/check.py"
with patch.object(sys, "path", sys.path.copy()):
    TRIAL = runpy.run_path(str(SCRIPT))
PAIRS = TRIAL["PAIRS"]


class ReminderReview(unittest.TestCase):
    def run_profile(self, flag, expected):
        with patch.dict(os.environ, ANTI_SLOP_AST=flag), patch.object(sys, "path", sys.path.copy()), \
                redirect_stdout(io.StringIO()) as out, self.assertRaises(SystemExit) as result:
            runpy.run_path(str(SCRIPT), run_name="__main__")
        self.assertEqual(result.exception.code, expected, out.getvalue())
        return out.getvalue().splitlines()

    def test_contract_neighbors_and_sql_do_not_need_a_parser_or_subprocess(self):
        with patch("subprocess.Popen", side_effect=AssertionError):
            rows = self.run_profile("", 0)
        self.assertEqual(len(rows), len(PAIRS))
        self.assertEqual(sum(row.endswith("not checked") for row in rows), 6)
        for path in ("worker.py", "preview.js", "queue.ts"):
            self.assertIn(path + " | LOGIC001 | matched", rows)
        self.assertIn("pending.sql | QUALITY006 | matched", rows)
        for pair in PAIRS:
            self.assertEqual(pair.source.count(pair.wrong), 1)
            self.assertIn(pair.wrong, pair.source.splitlines()[pair.line - 1])
        for number, (days, enabled, expected) in enumerate(TRIAL["EXAMPLES"], 1):
            with self.subTest(case=number):
                self.assertIs(expected, enabled and 1 <= days <= 3)

    def test_requested_parser_absence_is_incomplete(self):
        with patch.dict(sys.modules, {"ast_grep_py": None}):
            self.assertIn("window.go | RANGE002 | not checked", self.run_profile("1", 2))

    def test_missed_wrong_line_unavailable_and_persistent_signals_fail(self):
        pair = PAIRS[0]
        grade = TRIAL["grade"]
        wrong_line = [("findings", "LOGIC001", pair.line + 1, pair.case)]
        for before, after, expected in (([], [], "unexpected result"), (wrong_line, [], "unexpected result"),
                                        ([], wrong_line, "signal on fix"), ([], None, "not checked")):
            with patch.dict(grade.__globals__, inspect=Mock(side_effect=[before, after])):
                self.assertEqual(grade(pair), expected)
        with patch.dict(TRIAL["main"].__globals__, grade=lambda pair: "unexpected result"), redirect_stdout(io.StringIO()):
            self.assertEqual(TRIAL["main"](), 1)
        with patch.object(TRIAL["business"], "apply"):
            self.assertEqual(grade(pair), "not checked")
        with patch.object(TRIAL["verify"], "review_bytes", return_value={"status": "incomplete"}):
            self.assertEqual(grade(PAIRS[-2]), "not checked")

    if os.environ.get("ANTI_SLOP_AST") == "1":
        def test_optional_guards_and_known_miss(self):
            rows = self.run_profile("1", 0)
            self.assertIn("retry.go | policy probe | known gap", rows)
            self.assertEqual(sum(row.endswith(" | matched") for row in rows), 9)
            self.assertFalse(any(row.endswith("not checked") for row in rows))
