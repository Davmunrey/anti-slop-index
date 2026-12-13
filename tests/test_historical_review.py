# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Exercise the historical review protocol without downloading or running sample code."""
from contextlib import redirect_stderr, redirect_stdout
import hashlib
import io
import json
from pathlib import Path
import runpy
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parents[1] / "evals/results/2026-12-13-review-trial"
TRIAL = runpy.run_path(str(HERE / "check.py"))
BASELINE = runpy.run_path(str(HERE / "ruff_f.py"))["baseline"]
PAIRS = TRIAL["manifest"]()
A, B = (PAIRS[0][s]["sha256"] for s in ("before", "after"))
C, D = (PAIRS[1][s]["sha256"] for s in ("before", "after"))


class HistoricalReview(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_inventory_and_hash_pins(self):
        self.assertEqual(len({p["project"] for p in PAIRS}), 3)
        for row in PAIRS:
            self.assertRegex(row["fix"], "^[0-9a-f]{40}$")
            self.assertIn(row["cause"], TRIAL["CAUSES"] - {"other"})
            for side in ("before", "after"):
                self.assertRegex(row[side]["sha256"], "^[0-9a-f]{64}$")
                self.assertTrue(row[side]["lines"])
        with patch.object(TRIAL["Path"], "read_text", return_value="[]"):
            self.assertRaises(ValueError, TRIAL["manifest"])
        with patch.object(TRIAL["verify_compare"], "_git", side_effect=["2", "x", "1", "x", "0"]):
            files = TRIAL["snapshots"](self.root, PAIRS[:1])
            self.assertEqual(files, {A: None, B: None})
            self.assertRaises(ValueError, TRIAL["read_blob"], self.root, PAIRS[0], "before")

    def test_blind_packet_and_reference_never_import_sources(self):
        code = b'raise RuntimeError("never run this")\n'
        token = hashlib.sha256(code).hexdigest()
        pair = dict(PAIRS[0], before={"sha256": token, "lines": [1]})
        with patch.object(TRIAL["verify_compare"], "_git", side_effect=[str(len(code)), code.decode()]) as read:
            self.assertEqual(TRIAL["read_blob"](self.root, pair, "before"), code)
            self.assertIn(pair["fix"] + "^1:", read.call_args.args[-1])
        out = self.root / "packet"
        TRIAL["packet"](out, {token: code})
        self.assertEqual([p.name for p in out.iterdir()], [token + ".txt"])
        self.assertRaises(ValueError, TRIAL["packet"], HERE / "packet", {token: code})
        self.assertRaises(ValueError, TRIAL["packet"], self.root / "other", {A: None})
        issues = [dict(line=1, rule=r) for r in ("F821", "F821", "B905")]
        with patch.dict(BASELINE.__globals__, check_python=lambda text, suffix: issues):
            self.assertEqual(BASELINE(out), {token: [{"line": 1, "cause": "name"}]})
        with patch.dict(BASELINE.__globals__, check_python=lambda text, suffix: [dict(rule="invalid-syntax")]):
            self.assertEqual(BASELINE(out), {token: None})
        with patch("scorer.verify_python.check_python", side_effect=FileNotFoundError), \
                patch.object(sys, "argv", ["ruff_f.py", str(out)]), redirect_stdout(io.StringIO()) as output:
            runpy.run_path(str(HERE / "ruff_f.py"), run_name="__main__")
            self.assertEqual(json.loads(output.getvalue()), {token: None})
        (out / (token + ".txt")).write_bytes(b"changed")
        self.assertRaises(ValueError, BASELINE, out)
        (out / (token + ".txt")).unlink()
        (out / "large.txt").write_bytes(b"x" * (128 * 1024 + 1))
        self.assertRaises(ValueError, BASELINE, out)
        (out / "large.txt").unlink()
        (out / "link.txt").symlink_to(out)
        self.assertRaises(ValueError, BASELINE, out)

    def test_target_cause_and_location_must_agree(self):
        grade = TRIAL["grade"]
        result = grade(PAIRS[:2], {A: {(67, "name")}, B: {(67, "name")},
                                  C: {(62, "name"), (63, "precision")}, D: set()})
        self.assertEqual(result["counts"], dict(detected=1, missed=1, false_alarms=1, clear=1,
                                                other_locations=2, missing=0, incomplete=0, complete_pairs=2))

    def test_only_complete_pairs_enter_comparison(self):
        files = {A: b"first", B: b"second", C: b"third", D: b"fourth"}
        answers = {A: {(67, "name")}, B: set(), C: None}
        with patch.dict(TRIAL["compare"].__globals__, review=lambda data: set()):
            result = TRIAL["compare"](PAIRS[:2], files, answers)
        counts = result["submitted"]["counts"]
        self.assertEqual((counts["incomplete"], counts["missing"], counts["missed"]), (1, 1, 0))
        common = result["same_complete_pairs"]
        self.assertEqual(common["fixes"], [PAIRS[0]["fix"]])
        self.assertEqual((common["anti_slop"]["missed"], common["submitted"]["detected"]), (1, 1))
        self.assertEqual(common["detections"], dict(both=0, anti_slop_only=0, submitted_only=1, neither=0))

    def test_archived_counts_and_joint_detection_are_reproducible(self):
        archive = json.loads((HERE / "result.json").read_text(encoding="utf-8"))
        self.assertEqual([p["fix"] for p in PAIRS], archive["same_complete_pairs"]["fixes"])
        self.assertEqual(archive["same_complete_pairs"]["detections"],
                         dict(both=2, anti_slop_only=0, submitted_only=0, neither=8))
        for run in ("anti_slop", "submitted"):
            self.assertEqual(archive[run]["counts"], archive["same_complete_pairs"][run])
            self.assertEqual(archive[run]["counts"]["complete_pairs"], 10)
            self.assertEqual([i for i, row in enumerate(archive[run]["outcomes"], 1)
                              if row["before"] == "detected"], [1, 4])
            self.assertTrue(all(row["after"] == "clear" for row in archive[run]["outcomes"]))
        with patch.dict(TRIAL["compare"].__globals__, review=lambda data: {(67, "name")}):
            common = TRIAL["compare"](PAIRS[:1], {A: b"first", B: b"second"}, {A: set(), B: set()})
        self.assertEqual(common["same_complete_pairs"]["detections"]["anti_slop_only"], 1)

    def test_invalid_submissions_and_missing_blobs(self):
        path = self.root / "input.json"
        files = {A: b"one\n", B: None}
        load = TRIAL["submission"]
        self.assertRaises(ValueError, load, path, files)
        hit = dict(line=1, cause="name")
        for value in (False, [1], [hit, hit], [dict(hit, line=True)], [dict(hit, line=2)],
                      [dict(hit, cause="unknown")], [dict(hit, text="private")]):
            path.write_text(json.dumps({A: value}))
            self.assertRaises(ValueError, load, path, files)
        for raw in ('{"key":[],"key":[]}', '{"alien":null}', " " * 262145):
            path.write_text(raw)
            self.assertRaises(ValueError, load, path, files)
        path.write_text(json.dumps({A: [hit], B: []}))
        self.assertEqual(load(path, files), {A: {(1, "name")}, B: None})
        path.write_text(json.dumps({A: None}))
        self.assertEqual(load(path, files), {A: None})

    def test_unavailable_checks_and_cli(self):
        verify = TRIAL["verify"]
        with patch.object(verify, "check_python", side_effect=FileNotFoundError):
            self.assertIsNone(TRIAL["review"](b"x = 1"))
        with patch.object(verify, "check_python", return_value=[]):
            self.assertEqual(TRIAL["review"](b"x = 1"), set())
        main = TRIAL["main"]
        with patch.dict(main.__globals__, snapshots=lambda root, pairs: {A: None}), \
                redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err:
            self.assertEqual(main([str(self.root)]), 2)
            result = json.loads(out.getvalue())["anti_slop"]["counts"]
            self.assertEqual((result["incomplete"], result["missing"], result["clear"]), (1, 19, 0))
            self.assertEqual(main([str(self.root), "--packet", str(self.root / "private")]), 2)
            self.assertNotIn("private", err.getvalue())
        all_files = {p[s]["sha256"]: b"x = 1" for p in PAIRS for s in TRIAL["SIDES"]}
        with patch.dict(main.__globals__, snapshots=lambda root, pairs: all_files, review=lambda data: set()), \
                redirect_stdout(io.StringIO()):
            self.assertEqual(main([str(self.root)]), 0)
            self.assertEqual(main([str(self.root), "--packet", str(self.root / "pack")]), 0)
