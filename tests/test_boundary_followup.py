# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Exercise the follow-up rubric without locking in the checker's current hit rate."""
import io
import json
from pathlib import Path
import runpy
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import Mock, patch

HERE = Path(__file__).resolve().parents[1] / "evals/results/2026-12-13-boundary-control"
SCRIPT = str(HERE / "followup.py")
TRIAL = runpy.run_path(SCRIPT)


class FollowupTests(unittest.TestCase):
    def test_pinned_labels_and_drift(self):
        for name in TRIAL["DIGESTS"]:
            pairs = TRIAL["load_pairs"](HERE / name)
            self.assertTrue(pairs)
            self.assertEqual(len({p["id"] for p in pairs}), len(pairs))
            for pair in pairs:
                self.assertIn(pair["line"], range(1, len(pair["before"].splitlines()) + 1))
            with tempfile.TemporaryDirectory() as tmp:
                changed = Path(tmp) / name
                changed.write_bytes((HERE / name).read_bytes() + b" ")
                with self.assertRaisesRegex(ValueError, "changed"):
                    TRIAL["load_pairs"](changed)

    def test_exact_target_other_locations_and_any_advice_on_a_fix(self):
        rule = "PY-INDEX001"
        pairs = [dict(id=key, rule=rule, line=2, before="a", after="b") for key in "wxyz"]
        hit, wrong, moved = (rule, 2), ("PY-ZERO001", 2), (rule, 4)
        review = Mock(side_effect=[{hit, moved}, {wrong}, {wrong}, set(), None, {hit}, {hit}, None])
        row = TRIAL["measure"](pairs, review)[rule]
        self.assertEqual(row, dict(pairs=4, hits=["w"], other={"w": [moved], "x": [wrong]},
                                   after={"w": [wrong]}, incomplete=["y", "z"]))
        self.assertEqual([call.args for call in review.call_args_list], [("a",), ("b",)] * 4)

    def test_cli_keeps_datasets_separate_and_fails_on_incomplete_reviews(self):
        for limit, status in ((131072, 0), (0, 1)):
            output = io.StringIO()
            with patch("scorer.verify_calls.MAX_MODULE", limit), patch.object(sys, "path", sys.path.copy()), \
                    redirect_stdout(output), self.assertRaises(SystemExit) as result:
                runpy.run_path(SCRIPT, run_name="__main__")
            self.assertEqual(result.exception.code, status)
            scores = json.loads(output.getvalue())
            self.assertEqual(scores.keys(), TRIAL["DIGESTS"].keys())
            for name, groups in scores.items():
                self.assertEqual(set(groups), {"PY-INDEX001", "PY-ZERO001", "PY-PRECISION001"})
                self.assertEqual(sum(r["pairs"] for r in groups.values()), len(TRIAL["load_pairs"](HERE / name)))
                for row in groups.values():
                    self.assertEqual(len(row["incomplete"]), row["pairs"] if status else 0)
                    self.assertEqual((row["after"], row["other"]), ({}, {}))
