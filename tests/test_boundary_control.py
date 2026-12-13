# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Check the frozen boundary control independently of the historical trial."""
import io
import json
import runpy
import sys
import tempfile
import unittest
from collections import Counter
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import Mock, patch

HERE = Path(__file__).resolve().parents[1] / "evals/results/2026-12-13-boundary-control"
CONTROL = runpy.run_path(str(HERE / "measure.py"))


class BoundaryControl(unittest.TestCase):
    def test_paired_fixes_and_targets(self):
        pairs = CONTROL["load_pairs"]()
        self.assertEqual(Counter(p["cause"] for p in pairs), {"index": 6, "precision": 6, "zero": 6})
        self.assertEqual(len({p["id"] for p in pairs}), 18)
        sources = [p[side] for p in pairs for side in ("before", "after")]
        self.assertEqual(len({s["source"] for s in sources}), 36)
        for sample in sources:
            self.assertTrue(sample["lines"])
            for line in sample["lines"]:
                self.assertIn(line, range(1, len(sample["source"].splitlines()) + 1))
        for row in CONTROL["measure"](pairs).values():
            self.assertEqual((row["incomplete"], row["after"], row["other"]), (0, 0, 0))

    def test_preserve_each_known_match_even_if_another_is_added(self):
        # A new hit must not mask a lost one in the same group.
        pairs = {pair["id"]: pair for pair in CONTROL["load_pairs"]()}
        initial = ("i01", "i02", "p02", "p06", "z01")
        later = ("i03", "i04", "i05", "p01", "p03", "p05", "z03", "z06")
        for case in initial + later:
            with self.subTest(case=case):
                pair = pairs[case]
                result = CONTROL["measure"]([pair])
                self.assertEqual(result[pair["cause"]]["before"], 1)

    def test_hit_once_per_side_and_keep_unrelated_locations_separate(self):
        pair = {"cause": "index", "before": {"source": "a", "lines": [1, 3]}, "after": {"source": "b", "lines": [4]}}
        rule = "PY-INDEX001"
        review = Mock(side_effect=[{(rule, 1), (rule, 3), (rule, 4), ("PY-ZERO001", 1)}, {(rule, 4)},
                                   {(rule, 1)}, None])
        result = CONTROL["measure"]([pair, pair], review)
        self.assertEqual(result["index"], {"pairs": 2, "before": 1, "after": 1, "other": 2, "incomplete": 1})
        self.assertEqual([call.args for call in review.call_args_list], [("a",), ("b",)] * 2)

    def test_parse_without_running_source_and_reject_invalid_or_truncated_reviews(self):
        observe = CONTROL["observe"]
        self.assertEqual(observe("raise RuntimeError('never run')"), set())
        self.assertIsNone(observe("def ("))
        self.assertIsNone(observe("#" * 140000))

    def test_cli_prints_a_report_and_fails_on_incomplete_reviews(self):
        for limit, status in ((131072, 0), (0, 1)):
            output = io.StringIO()
            budget = patch("scorer.verify_calls.MAX_MODULE", limit)
            with budget, patch.object(sys, "path", sys.path.copy()), redirect_stdout(output), \
                    self.assertRaises(SystemExit) as result:
                runpy.run_path(str(HERE / "measure.py"), run_name="__main__")
            self.assertEqual(result.exception.code, status)
            groups = json.loads(output.getvalue())
            self.assertEqual(set(groups), {"index", "precision", "zero"})
            for row in groups.values():
                self.assertEqual(row["incomplete"], 6 if status else 0)

    def test_reject_drift_before_grading(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "changed.json"
            file.write_text("{}", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "control cases changed"):
                CONTROL["load_pairs"](file)
