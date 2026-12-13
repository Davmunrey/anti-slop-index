# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Check the seat policy, the published replay and its CLI output together."""
import io
import json
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from scorer import business, web
from scripts import booking

PAIR = Path(__file__).resolve().parents[1] / "examples/booking/pair.json"


class Booking(unittest.TestCase):
    def test_all_conditions_and_inputs_against_the_policy(self):
        rows = (("sold", [201, 201, 409, 409]), ("held", [201, 409, 201, 409]),
                ("sold and held", [201, 201, 201, 409]), ("sold or held", [201, 409, 409, 409]))
        inputs = [(False, False, 201), (False, True, 409), (True, False, 409), (True, True, 409)]
        expected = []
        for condition, results in rows:
            source = f"def reserve(sold, held):\n    if {condition}:\n        return 409\n    return 201\n"
            cases = []
            for index, (sold, held, target) in enumerate(inputs):
                result = results[index]
                cases.append({"sold": sold, "held": held, "expected": target, "actual": result,
                              "line": 4 if result == 201 else 3, "rule": None if result == target else "LOGIC001"})
            expected.append({"condition": condition, "source": source, "cases": cases})
        with patch("socket.socket", side_effect=AssertionError), patch("subprocess.Popen", side_effect=AssertionError):
            data = booking.payload()
        # JSON distinguishes Boolean inputs from 0 and 1.
        self.assertEqual(json.dumps(data, sort_keys=True), json.dumps({"variants": expected}, sort_keys=True))

    def test_incomplete_or_inconsistent_reviews_stop_the_build(self):
        apply = business.apply

        def shifted(report, data, cases):
            results = apply(report, data, cases)
            for hit in report["findings"]:
                hit["line"] += 1
            return results

        with patch.object(business, "apply", return_value={1: "unknown"}), self.assertRaises(ValueError):
            booking.payload()
        with patch.object(business, "apply", side_effect=shifted), self.assertRaises(ValueError):
            booking.payload()

    def test_download_replays_the_held_seat_with_the_documented_cli(self):
        rows = booking.payload()["variants"]
        pair = json.loads(PAIR.read_text(encoding="utf-8"))
        self.assertEqual(pair["original"], rows[0]["source"])
        self.assertEqual(pair["corrected"], rows[3]["source"])
        self.assertEqual(pair["example"]["function"], "reserve")
        self.assertEqual(pair["example"]["file"], "booking.py")
        self.assertEqual(json.dumps(pair["example"]["args"]), "[false, true]")
        self.assertEqual(pair["example"]["expected"], 409)
        guide = PAIR.with_name("README.md").read_text(encoding="utf-8")
        self.assertIn("node bin/anti-slop.cjs code cases --replay examples/booking/pair.json", guide)
        args = ["cases", "--replay", str(PAIR)]
        with redirect_stdout(io.StringIO()) as output:
            self.assertEqual(web.code_main(args), 0)
        self.assertIn(output.getvalue(), guide)
        with redirect_stdout(io.StringIO()) as output:
            self.assertEqual(web.code_main([*args, "--json"]), 0)
        summary = json.loads(output.getvalue())
        self.assertEqual(summary["status"], "matched")
        self.assertEqual(summary["original"]["findings"], [{"case": 1, "line": 4, "rule": "LOGIC001"}])
        self.assertEqual(summary["corrected"]["result"], "match")
        self.assertEqual(summary["corrected"]["findings"], [])
