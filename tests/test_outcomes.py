# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Exercise the documented sample, pairing, incomplete usage and CLI exit codes."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

EVALS = Path(__file__).resolve().parents[1] / "evals"
sys.path.insert(0, str(EVALS))

import check_outcomes as outcomes  # noqa: E402


def row(run=1, case="contract"):
    return {"case": case, "run": run,
            "baseline": {"checks": {"api": True, "status": False}},
            "candidate": {"checks": {"status": True, "api": False}}}


class Outcomes(unittest.TestCase):
    def test_pair_by_name_and_keep_reversals_in_separate_runs(self):
        second = row(2)
        second["candidate"], second["baseline"] = second["baseline"], second["candidate"]
        other = row(case="search")
        other["baseline"]["checks"] = other["candidate"]["checks"] = {"api": True}
        report = outcomes.compare([second, other, row()])
        self.assertEqual(report, outcomes.compare([row(), other, second]))
        api, status, unchanged = report["checks"]
        self.assertEqual((api["regressions"], api["fixes"]), ([1], [2]))
        self.assertEqual((status["regressions"], status["fixes"]), ([2], [1]))
        self.assertEqual(unchanged["runs"], 1)
        self.assertEqual(report["totals"]["cases"], 2)
        self.assertEqual(report["totals"]["checks"], 5)
        self.assertNotIn("search", outcomes.markdown(report))

    def test_partial_usage_is_never_an_estimate(self):
        first, second = row(), row(2)
        first["baseline"].update(tokens=0, tool_calls=0)
        second["baseline"].update(tokens=50, tool_calls=1)
        first["candidate"].update(tokens=100, tool_calls=3)
        second["candidate"].update(tool_calls=1)
        usage = outcomes.compare([first, second])["usage"]
        self.assertEqual(usage["tokens"], {"baseline": 50, "candidate": None, "delta": None})
        self.assertEqual(usage["tool_calls"], {"baseline": 1, "candidate": 4, "delta": 3})

    def test_malformed_pairs(self):
        for rows in ([], {}, [None], [row(), row()], [row(0)], [row(True)], [row(1.0)],
                     [row(case="")], [row(case="a" * 65)], [row(case="x|y")],
                     [dict(row(), extra=True)], [dict(row(), candidate=None)]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                outcomes.compare(rows)
        for changes in ({"checks": {}}, {"checks": []}, {"checks": {"api": True}},
                        {"checks": {"api": 1, "status": False}}, {"tokens": None},
                        {"tokens": False}, {"tokens": 0.1}, {"tool_calls": -1}, {"cost": 2}):
            bad = row()
            bad["baseline"].update(changes)
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                outcomes.compare([bad])
        second = row(2)
        for arm in outcomes.ARMS:
            second[arm]["checks"] = {"renamed": True}
        with self.assertRaises(ValueError):
            outcomes.compare([row(), second])

    def cli(self, data, *args):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "outcomes.json"
            path.write_bytes(data)
            return subprocess.run([sys.executable, str(EVALS / "check_outcomes.py"), str(path), *args],
                                  capture_output=True, text=True)

    def test_documented_gain_still_has_a_regression(self):
        sample = (EVALS / "OUTCOMES.md").read_bytes().split(b"```json")[1].split(b"```")[0]
        result = self.cli(sample)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("| `contract` | `api` | 2 | 1 | 0 | 0 |", result.stdout)
        self.assertIn("| Tokens | 220 | 200 | -20 |", result.stdout)
        self.assertIn("| Tool calls | unavailable", result.stdout)
        gated = self.cli(sample, "--json", "--fail-on-regression")
        self.assertEqual(gated.returncode, 1, gated.stderr)
        self.assertEqual(json.loads(gated.stdout)["totals"], {
            "cases": 1, "runs": 2, "checks": 6, "baseline_passes": 3, "candidate_passes": 4,
            "regressions": 1, "fixes": 2, "remaining_failures": 1,
        })

    def test_preexisting_failures_do_not_trip_the_gate(self):
        unchanged = row()
        unchanged["candidate"] = unchanged["baseline"]
        result = self.cli(json.dumps([unchanged]).encode(), "--fail-on-regression")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_reject_bad_files_without_echoing_input(self):
        duplicate = json.dumps([row()]).replace('"api": true', '"api": false, "api": true')
        injected = row()
        for arm in outcomes.ARMS:
            injected[arm]["checks"] = {"x\n::warning::test": True}
        for data in (b"\xff", b"{", duplicate.encode(), json.dumps([injected]).encode()):
            with self.subTest(data=data):
                result = self.cli(data, "--json", "--fail-on-regression")
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, "")
                self.assertNotIn("::warning::", result.stderr)
                self.assertNotIn("Traceback", result.stderr)
