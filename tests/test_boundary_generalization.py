# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Keep frozen labels separate from the Python scanner's input."""
import io
import json
import runpy
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import Mock, patch

HERE = Path(__file__).resolve().parents[1] / "evals/results/2026-12-13-boundary-control"
SCRIPT = str(HERE / "generalization.py")
TRIAL = runpy.run_path(SCRIPT)


class GeneralizationTests(unittest.TestCase):
    def test_hashes_and_targets(self):
        for name in TRIAL["DIGESTS"]:
            cases = TRIAL["load"](HERE / name)
            self.assertEqual(len({case["id"] for case in cases}), len(cases))
            for case in cases:
                self.assertIn(case["cause"], TRIAL["RULES"])
                if name.startswith("controls"):
                    self.assertTrue(case["source"] and case["rationale"])
                    continue
                self.assertTrue(case["probe"])
                self.assertNotEqual(case["before"]["source"], case["after"]["source"])
                for side in ("before", "after"):
                    sample = case[side]
                    self.assertTrue(sample["lines"])
                    for line in sample["lines"]:
                        self.assertIn(line, range(1, len(sample["source"].splitlines()) + 1))
            with tempfile.TemporaryDirectory() as tmp:
                changed = Path(tmp) / name
                changed.write_bytes((HERE / name).read_bytes() + b" ")
                with self.assertRaisesRegex(ValueError, "changed"):
                    TRIAL["load"](changed)

    def test_only_complete_pairs_get_credit_and_controls_cannot_earn_hits(self):
        pair = {"cause": "index", "before": {"source": "a", "lines": [1, 3]},
                "after": {"source": "b", "lines": [2]}}
        cases = [dict(pair, id=key) for key in "wxyz"] + [{"id": "ok", "cause": "index", "source": "c"}]
        hit, also, wrong = ("PY-INDEX001", 1), ("PY-INDEX001", 3), ("PY-ZERO001", 1)
        review = Mock(side_effect=[{hit, also}, {wrong}, {wrong}, set(), None, set(), {hit}, None, {hit}])
        row = TRIAL["measure"](cases, review)["index"]
        self.assertEqual(row, {"cases": 5, "hits": ["w"], "misses": ["x"], "other": {"x": [wrong], "ok": [hit]},
                               "after": {"w": [wrong]}, "incomplete": ["y", "z"]})
        self.assertEqual([call.args for call in review.call_args_list], [("a",), ("b",)] * 4 + [("c",)])

    def test_cli_fails_on_incomplete_reviews_and_keeps_each_control_separate(self):
        sizes = {"independent-v3.json": 8, "blind-v4.json": 12, "controls.json": 10,
                 "blind-v5.json": 18, "controls-v5.json": 8, "blind-v6.json": 15, "controls-v6.json": 10,
                 "blind-v7.json": 15, "controls-v7.json": 10}
        known = {"unix_microseconds", "archive_blocks", "sample_midpoint", "odd_component",
                 "fuel_consumption", "build_pass_rate", "weighted_grade",
                 "upper_median", "csv_fields", "path_is_absolute"}
        for limit, status in ((131072, 0), (0, 1)):
            output = io.StringIO()
            with patch("scorer.verify_calls.MAX_MODULE", limit), patch.object(sys, "path", sys.path.copy()), \
                    redirect_stdout(output), self.assertRaises(SystemExit) as result:
                runpy.run_path(SCRIPT, run_name="__main__")
            self.assertEqual(result.exception.code, status)
            scores = json.loads(output.getvalue())
            self.assertEqual(scores.keys(), sizes.keys())
            if not status:
                matches = {key for row in scores["blind-v4.json"].values() for key in row["hits"]}
                self.assertLessEqual(known, matches)
            for name, groups in scores.items():
                self.assertEqual(groups.keys(), TRIAL["RULES"].keys())
                for row in groups.values():
                    self.assertEqual(row["cases"], sizes[name])
                    self.assertEqual(len(row["incomplete"]), row["cases"] if status else 0)
                    self.assertEqual((row["after"], row["other"]), ({}, {}))
                    expected = 0 if status or name.startswith("controls") else row["cases"]
                    self.assertEqual(len(row["hits"]) + len(row["misses"]), expected)
                    if name in ("independent-v3.json", "blind-v4.json", "blind-v6.json"):
                        self.assertEqual(row["misses"], [])

    def test_preserve_each_match_and_keep_new_controls_quiet(self):
        # A gain on another function must not hide a regression.
        first_v6 = {"aligned_offset", "archive_parts", "command_token", "event_millis", "first_label",
                    "last_checkpoint", "ledger_window", "negative_tile", "period_change", "quickest_route",
                    "request_sample", "reserve_blocks", "response_header", "revision_tags", "seek_midpoint",
                    "sensor_scale", "token_prefix", "unit_price", "whole_adjustment"}
        for name in ("blind-v5.json", "blind-v6.json"):
            pairs = TRIAL["load"](HERE / name)
            expected = (first_v6 if name == "blind-v6.json"
                        else {x["id"] for x in pairs} - {"best_bid", "banner"})
            scores = TRIAL["measure"](pairs)
            self.assertLessEqual(expected, {key for row in scores.values() for key in row["hits"]})
