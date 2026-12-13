# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Use synthetic Git responses to exercise both live reviewers without downloads."""
from contextlib import redirect_stderr, redirect_stdout
import hashlib
import io
import json
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "evals/results/2026-12-13-review-trial/replay.py"
REPLAY = runpy.run_path(str(SCRIPT))


class HistoricalReplay(unittest.TestCase):
    def simulate(self, missing=False):
        trial, baseline, archive = REPLAY["frozen_trial"]()
        pairs = trial["manifest"]()
        blobs = {}
        for pair in pairs:
            for side, suffix in (("before", "^1"), ("after", "")):
                target = pair["fix"] + suffix + ":" + pair["file"]
                text = f'# {len(blobs)}\nraise RuntimeError("private sample")\n' + "\n" * 1600
                pair[side]["sha256"] = hashlib.sha256(text.encode()).hexdigest()
                blobs[target] = text
        if missing:
            blobs[next(iter(blobs))] += "# changed\n"

        def git(*args):
            data = blobs[args[-1]]
            return str(len(data)) if args[-2] == "-s" else data

        def lint(source, suffix):
            if source.startswith(("# 0\n", "# 1\n")):
                return [dict(rule="F821", line=67, column=1, name="undefined-name")]
            return []

        trial["manifest"] = lambda: pairs
        with tempfile.TemporaryDirectory() as temp, \
                patch.dict(REPLAY["run"].__globals__, frozen_trial=lambda: (trial, baseline, archive)), \
                patch.object(trial["verify_compare"], "_git", side_effect=git), \
                patch.object(trial["verify"], "check_python", side_effect=lint), \
                patch.dict(baseline.__globals__, check_python=lint), redirect_stdout(io.StringIO()) as out:
            path = Path(temp) / "report.json"
            code = REPLAY["main"]([temp, str(path), "--commit", "a" * 40, "--ruff-version", "ruff 0.17.7"])
            self.assertNotIn("private sample", out.getvalue() + path.read_text())
            self.assertEqual(list(Path(temp).iterdir()), [path])
            return code, json.loads(path.read_text()), out.getvalue()

    def test_quality_does_not_gate_a_complete_replay(self):
        code, result, summary = self.simulate()
        self.assertEqual((code, result["commit"], result["verified"]), (0, "a" * 40, 20))
        self.assertIn("20/20 source snapshots", summary)
        self.assertIn("only", summary.lower())
        for label in ("Anti-Slop", "Ruff F"):
            counts = result["counts"][label]
            self.assertEqual((counts["detected"], counts["missed"], counts["false_alarms"]), (1, 9, 1))
            self.assertEqual(counts["detected_and_clear"], 0)
            self.assertEqual(result["counts"]["Recorded " + label]["detected_and_clear"], 2)

    def test_wrong_digest_means_incomplete_for_both_live_checks(self):
        code, result, summary = self.simulate(missing=True)
        self.assertEqual((code, result["verified"], result["complete"]), (2, 19, False))
        self.assertIn("9/10 pairs", summary)
        self.assertEqual(result["cases"][0]["verified"], {"before": False, "after": True})
        for label in ("Anti-Slop", "Ruff F"):
            counts = result["counts"][label]
            self.assertEqual((counts["incomplete"], counts["missed"], counts["false_alarms"]), (1, 9, 1))

    def test_modified_labels_and_untrusted_version_text_are_rejected(self):
        with patch.dict(REPLAY["frozen_trial"].__globals__["PINS"], {"pairs.json": "0" * 64}):
            self.assertRaises(ValueError, REPLAY["frozen_trial"])
        with redirect_stderr(io.StringIO()) as errors, redirect_stdout(io.StringIO()) as output:
            self.assertEqual(REPLAY["main"]([".", "out", "--commit", "a" * 40,
                                             "--ruff-version", "ruff 0.17.7\nprivate"]), 2)
            self.assertFalse(output.getvalue())
            self.assertNotIn("private", errors.getvalue())

    def test_workflow_keeps_the_packet_off_the_artifact(self):
        source = (ROOT / ".github/workflows/historical-review.yml").read_text(encoding="utf-8")
        self.assertIn("pull_request:", source)
        self.assertIn("contents: read", source)
        self.assertIn("clone --quiet --bare", source)
        self.assertIn("set -euo pipefail", source)
        self.assertIn('test "$(git rev-parse --verify HEAD)" = "$GITHUB_SHA"', source)
        for forbidden in ("pull_request_target", "secrets.", ": write", "continue-on-error"):
            self.assertNotIn(forbidden, source)
        upload = source.split("actions/upload-artifact@", 1)[1]
        self.assertIn("path: ${{ runner.temp }}/historical.json\n", upload)
        self.assertNotIn("mirrors", upload)
