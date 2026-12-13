# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""All observations are synthetic. Nothing in this file describes an external participant."""
from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch

TRIAL = Path(__file__).resolve().parents[1] / "evals/results/2026-12-13-review-roadmap"
SCRIPT = runpy.run_path(str(TRIAL / "scorecard.py"))
scorecard = SCRIPT["scorecard"]


def record(kind, number, **fields):
    return dict(kind=kind, id=f"{number:012x}", **fields)


def cohort():
    projects = [record("project", i, returned=i < 2) for i in range(3)]
    teams = [record("team", 10 + i, returned=i < 2) for i in range(3)]
    changes = [record("change", 20 + i, project=projects[i % 3]["id"],
                      label="regression" if i < 10 else "control", outcome="alarm" if i < 8 else "clear")
               for i in range(20)]
    decisions = [record("decision", 40 + i, team=teams[i % 3]["id"], outcome="right" if i < 12 else "wrong")
                 for i in range(15)]
    attempts = [record("attempt", 60 + i, seconds=300, outcome="unaided" if i < 8 else "assisted")
                for i in range(10)]
    reports = [record("report", 70 + i, author=f"{80 + i:012x}", outcome="replayed") for i in range(2)]
    return projects + teams + changes + decisions + attempts + reports


class ReviewScorecard(unittest.TestCase):
    def cli(self, raw=None, status=0):
        with tempfile.TemporaryDirectory() as folder, redirect_stdout(io.StringIO()) as out, \
                redirect_stderr(io.StringIO()) as err, patch("socket.socket", side_effect=AssertionError), \
                patch("subprocess.Popen", side_effect=AssertionError):
            path = Path(folder) / "private"
            if raw is not None:
                path.write_bytes(raw)
            self.assertEqual(SCRIPT["main"]([] if raw is None else [str(path)]), status)
            self.assertNotIn("private", out.getvalue() + err.getvalue())
            if status:
                self.assertIn("scorecard.md", err.getvalue())
                self.assertEqual(out.getvalue(), "")
                return
            self.assertEqual(err.getvalue(), "")
            return json.loads(out.getvalue())

    def test_empty_pilot_and_guide(self):
        empty = self.cli()
        self.assertEqual(empty, scorecard([]))
        for trial in empty.values():
            self.assertEqual(trial["status"], "pending")
            self.assertFalse(any(trial["counts"].values()))
        sample = (TRIAL / "scorecard.md").read_text(encoding="utf-8").split("```json\n")[1].split("```")[0]
        self.assertEqual({row["status"] for row in self.cli(sample.encode()).values()}, {"pending"})

    def test_unreadable_input_directory(self):
        with redirect_stderr(io.StringIO()) as err:
            self.assertEqual(SCRIPT["main"]([str(TRIAL)]), 2)
            self.assertNotIn(str(TRIAL), err.getvalue())

    def test_at_targets_outputs_only_counts(self):
        result = self.cli(json.dumps(cohort()).encode())
        self.assertEqual(result, scorecard(cohort()[::-1]))
        self.assertEqual(set(result), {"A", "B", "C"})
        for trial in result.values():
            self.assertEqual(trial["status"], "met")
            for key, threshold in trial["targets"].items():
                self.assertEqual(trial["counts"][key], threshold)
        self.assertEqual(result["A"]["counts"]["missed"], 2)
        self.assertEqual(result["B"]["counts"]["wrong"], 3)
        self.assertEqual(result["C"]["counts"]["assisted"], 2)
        self.assertNotIn("0000000000", json.dumps(result))

    def test_one_below_each_threshold(self):
        for trial, number, fields in [
                ("A", 20, dict(outcome="clear")), ("A", 30, dict(outcome="alarm")),
                ("A", 0, dict(returned=False)), ("B", 40, dict(outcome="wrong")),
                ("B", 10, dict(returned=False)), ("C", 60, dict(seconds=301)),
                ("C", 70, dict(outcome="failed"))]:
            with self.subTest(trial=trial, number=number):
                rows = cohort()
                next(r for r in rows if r["id"] == f"{number:012x}").update(fields)
                self.assertEqual(scorecard(rows)[trial]["status"], "missed")
        rows = [r for r in cohort() if r["id"] != "000000000002"]
        for row in rows:
            if row.get("project") == "000000000002":
                row["project"] = "000000000000"
        self.assertEqual(scorecard(rows)["A"]["status"], "missed")

    def test_incomplete_check_skipped_control_and_false_alarm_are_distinct(self):
        rows = cohort()
        controls = [r for r in rows if r.get("label") == "control"]
        for index, outcome in enumerate(("incomplete", "skipped", "alarm")):
            controls[index]["outcome"] = outcome
        result = scorecard(rows)["A"]
        self.assertEqual(result["status"], "pending")
        for key in ("incomplete_controls", "skipped_controls", "false_alarms"):
            self.assertEqual(result["counts"][key], 1)
        self.assertEqual(result["counts"]["clear_controls"], 7)
        controls[0]["outcome"] = controls[2]["outcome"] = "clear"
        self.assertEqual(scorecard(rows)["A"]["status"], "missed")

    def test_missing_data_never_implies_success(self):
        for trial, kind in [("A", "project"), ("A", "change"), ("B", "team"), ("B", "decision"),
                            ("C", "attempt"), ("C", "report")]:
            rows = cohort()
            row = next(r for r in rows if r["kind"] == kind)
            if "outcome" in row:
                row["outcome"] = "incomplete"
                self.assertEqual(scorecard(rows)[trial]["status"], "pending")
            rows.remove(row)
            self.assertEqual(scorecard(rows)[trial]["status"], "pending")

    def test_reject_duplicates_or_excess_instead_of_keeping_best(self):
        rows = cohort()
        for row in rows:
            self.assertRaises(ValueError, scorecard, rows + [dict(row)])
        for kind in ("report", "change", "decision", "attempt"):
            extra = dict(next(r for r in rows if r["kind"] == kind), id="fedcbafedcba")
            self.assertRaises(ValueError, scorecard, rows + [extra])
        pair = next(r for r in rows if r["kind"] == "decision")
        pair["team"] = "fedcbafedcba"
        self.assertRaises(ValueError, scorecard, rows)
        self.assertRaises(ValueError, scorecard, [rows[0]])

    def test_reject_private_fields_malformed_data_and_invalid_types(self):
        for raw in (b'{', b'{}', b'[{"id": 0, "id": 1}]', b'[null]', b'\xff', b' ' * 65537,
                    b'[' * 5000 + b']' * 5000):
            self.cli(raw, 2)
        attempt = record("attempt", 5, seconds=1, outcome="unaided")
        for row in [dict(attempt, **fields) for fields in
                    (dict(note="private"), dict(id="private"), dict(outcome="private"), dict(seconds=True),
                     dict(seconds=0), dict(seconds=0.1), dict(seconds=86401), dict(kind=[]))] + [
                         record("project", 1, returned=1),
                         record("change", 1, label="private", outcome="alarm", project="aaaaaaaaaaaa")]:
            self.cli(json.dumps([row]).encode(), 2)
