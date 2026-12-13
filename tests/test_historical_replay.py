# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Use synthetic Git responses to exercise both live reviewers without downloads."""
from collections import Counter
from contextlib import redirect_stderr, redirect_stdout
import hashlib
import io
import json
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "evals/results/2026-12-13-review-trial/replay.py"
REPLAY = runpy.run_path(str(SCRIPT))


class HistoricalReplay(unittest.TestCase):
    def test_exploratory_signals_require_the_channel_rule_and_target_line(self):
        trial, _, _ = REPLAY["frozen_trial"]()
        pairs = REPLAY["replication"](trial)
        expected = {"name": ("findings", "F821"), "precision": ("advice", "PY-PRECISION001"),
                    "zero": ("advice", "PY-ZERO001"), "index": ("advice", "PY-INDEX001")}
        verify, files, reports = Mock(), {}, {}
        for pair in pairs:
            channel, rule = expected.get(pair["cause"], ("advice", "UNKNOWN"))
            wrong = "advice" if channel == "findings" else "findings"
            for side in trial["SIDES"]:
                target = pair[side]
                blob = str(len(files)).encode()
                files[target["sha256"]] = blob
                report = dict(status="findings", edge_checks=True)
                signals = [dict(rule=rule, line=n) for n in target["lines"]]
                report[wrong] = signals
                report[channel] = [dict(rule=rule, line=max(target["lines"]) + 1),
                                   dict(rule="F401", line=target["lines"][0])]
                if side == "before":
                    report[channel].extend(signals * 2)
                reports[blob] = report

        def check(filename, data, calls):
            self.assertEqual(filename, "sample.py")
            return reports[data]

        verify.check_input.side_effect = check
        result = REPLAY["exploratory"]({**trial, "verify": verify}, pairs, files)
        self.assertTrue(result["complete"])
        self.assertEqual((result["checked_files"], result["incomplete_files"]), (20, 0))
        self.assertEqual(verify.check_input.call_count, 20)
        self.assertEqual(verify.ReviewInputs.return_value.finish.call_count, 20)
        self.assertEqual(len(result["cases"]), len(pairs))
        for index, pair in enumerate(pairs):
            row = result["cases"][index]
            cause = row["cause"]
            if cause == "attribute":
                self.assertEqual((row["before"]["outcome"], row["after"]["outcome"]), ("unmapped", "unmapped"))
                continue
            self.assertEqual(row["before"]["matches"], sorted(pair["before"]["lines"]))
            self.assertEqual(row["after"]["outcome"], "no_match")
            self.assertEqual(row["before"]["ungraded"], len(pair["before"]["lines"]) + 2)
            counts = result["by_cause"][cause]
            self.assertEqual((counts["channel"], counts["rule"]), expected[cause])
            self.assertEqual((counts["before"]["match"], counts["after"]["no_match"]), (2, 2))
        self.assertEqual(result["by_cause"]["attribute"]["before"]["unmapped"], 2)

    def test_multiple_target_lines_match_once_and_keep_other_locations_separate(self):
        locations = {("advice", "PY-ZERO001", n) for n in (30, 31, 32)}
        observation = (True, locations)
        self.assertEqual(REPLAY["assess"](observation, "zero", [32, 31]),
                         dict(outcome="match", matches=[31, 32], ungraded=1))
        self.assertEqual(REPLAY["assess"](observation, "index", [31]),
                         dict(outcome="no_match", matches=[], ungraded=3))

    def test_unavailable_advice_cannot_earn_credit_or_mask_an_undefined_name(self):
        verify = Mock()
        for flags in ({}, {"edge_checks": False}, {"edge_checks": True, "edge_checks_limited": True}):
            verify.check_input.return_value = dict(status="findings", findings=[dict(rule="F821", line=2)],
                                                   advice=[dict(rule="PY-INDEX001", line=3)], **flags)
            observation = REPLAY["observe"](verify, b"")
            self.assertEqual(REPLAY["assess"](observation, "name", [2])["outcome"], "match")
            self.assertEqual(REPLAY["assess"](observation, "index", [3])["outcome"], "incomplete")
        for report in (dict(status="incomplete"), dict(status="passed", level="text"),
                       dict(status="passed", calls_limited=True), dict(status="passed", duplicates_limited=True)):
            verify.check_input.return_value = report
            self.assertIsNone(REPLAY["observe"](verify, b""))

    def test_replication_has_two_fixes_per_cause_and_no_reused_snapshots(self):
        trial, _, _ = REPLAY["frozen_trial"]()
        extra = REPLAY["replication"](trial)
        self.assertEqual(Counter(row["cause"] for row in extra),
                         dict(name=2, precision=2, zero=2, attribute=2, index=2))
        pairs = trial["manifest"]() + extra
        self.assertEqual(len({p["fix"] for p in pairs}), 20)
        self.assertEqual(len({p[side]["sha256"] for p in pairs for side in trial["SIDES"]}), 40)
        self.assertEqual({p["project"] for p in extra}, {"TheAlgorithms/Python", "pallets/click", "pytest-dev/pytest"})
        for pair in extra:
            self.assertRegex(pair["fix"], "^[a-f0-9]{40}$")
            for side in trial["SIDES"]:
                self.assertRegex(pair[side]["sha256"], "^[a-f0-9]{64}$")
                self.assertTrue(pair[side]["lines"])
        with patch.dict(REPLAY["PINS"], {"replication.json": "0" * 64}):
            self.assertRaises(ValueError, REPLAY["frozen_trial"])

    def simulate(self, missing=False, bad_control=False, limited=False):
        trial, baseline, archive = REPLAY["frozen_trial"]()
        pairs = trial["manifest"]()
        extra = REPLAY["replication"](trial)
        blobs = {}
        for pair in pairs + extra:
            for side, suffix in (("before", "^1"), ("after", "")):
                target = pair["fix"] + suffix + ":" + pair["file"]
                text = f'# {len(blobs)}\nraise RuntimeError("private sample")\n' + "\n" * 1600
                pair[side]["sha256"] = hashlib.sha256(text.encode()).hexdigest()
                blobs[target] = text
        if missing:
            blobs[next(iter(blobs))] += "# changed\n"
        if bad_control:
            blobs[extra[0]["fix"] + ":" + extra[0]["file"]] += "# changed\n"

        def git(*args):
            data = blobs[args[-1]]
            return str(len(data)) if args[-2] == "-s" else data

        def lint(source, suffix):
            if source.startswith(("# 0\n", "# 1\n")):
                return [dict(rule="F821", line=67, column=1, name="undefined-name")]
            if source.startswith(("# 20\n", "# 21\n")):
                line = 11 if source.startswith("# 20\n") else 13
                return [dict(rule="F821", line=line, column=1, name="undefined-name")]
            return []

        review = trial["verify"].check_input

        def check(filename, data, calls):
            report = review(filename, data, calls)
            if limited:
                # Limit one name check and both sides of one precision example.
                report["edge_checks"] = True
                report["edge_checks_limited"] = data.startswith((b"# 0\n", b"# 24\n", b"# 25\n"))
            return report

        trial["manifest"] = lambda: pairs
        with tempfile.TemporaryDirectory() as temp, \
                patch.dict(REPLAY["run"].__globals__, frozen_trial=lambda: (trial, baseline, archive),
                           replication=lambda _: extra), \
                patch.object(trial["verify_compare"], "_git", side_effect=git), \
                patch.object(trial["verify"], "check_python", side_effect=lint), \
                patch.object(trial["verify"], "check_input", side_effect=check), \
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
        self.assertIn("Ten additional fixes", summary)
        self.assertIn("| name | yes | Anti-Slop | 1/2 | 1/2 | 0 |", summary)
        self.assertIn("| precision | no | Ruff F | 2/2 | 0/2 | 0 |", summary)
        self.assertIn("Exploratory Anti-Slop signals", summary)
        self.assertIn("| Additional | name | F821 (findings) | 1/2 | 1/2 |", summary)
        self.assertIn("| Additional | attribute | — | — | — | 4 | 0 |", summary)
        self.assertEqual(result["exploratory"]["by_cause"]["name"]["before"]["match"], 1)
        self.assertTrue(result["replication"]["complete"])
        self.assertEqual(set(result["replication"]["counts"]), {"Anti-Slop", "Ruff F"})
        for label in ("Anti-Slop", "Ruff F"):
            counts = result["counts"][label]
            self.assertEqual((counts["detected"], counts["missed"], counts["false_alarms"]), (1, 9, 1))
            self.assertEqual(counts["detected_and_clear"], 0)
            self.assertEqual(result["counts"]["Recorded " + label]["detected_and_clear"], 2)

    def test_partial_advice_warns_without_altering_the_frozen_gate(self):
        code, result, summary = self.simulate(limited=True)
        self.assertEqual(code, 0)
        self.assertTrue(result["complete"] and result["replication"]["complete"])
        self.assertLess(summary.index("Partial exploratory review"), summary.index("### Original trial"))
        self.assertIn("Original group completed advice checks on 19/20 files", summary)
        self.assertIn("Additional group completed advice checks on 18/20 files", summary)
        original = result["exploratory"]
        extra = result["replication"]["exploratory"]
        self.assertFalse(original["complete"])
        self.assertFalse(extra["complete"])
        self.assertEqual((original["incomplete_files"], extra["incomplete_files"]), (1, 2))
        name = original["cases"][0]["before"]
        self.assertFalse(name["advice_complete"])
        self.assertEqual(name["outcome"], "match")
        for side in ("before", "after"):
            self.assertEqual(extra["by_cause"]["precision"][side]["incomplete"], 1)
            self.assertEqual(extra["by_cause"]["precision"][side]["no_match"], 1)

    def test_missing_replication_fix_fails_without_inventing_a_clear_control(self):
        code, result, summary = self.simulate(bad_control=True)
        extra = result["replication"]
        self.assertEqual((code, result["complete"], extra["complete"], extra["verified"]), (2, True, False, 19))
        self.assertIn("| name | yes | Ruff F | 1/2 | 0/1 | 1 |", summary)
        self.assertIn("| Additional | name | F821 (findings) | 1/2 | 0/1 | 0 | 1 |", summary)
        self.assertEqual(extra["exploratory"]["cases"][0]["after"]["outcome"], "incomplete")
        self.assertEqual(len(extra["same_complete_pairs"]["fixes"]), 9)
        for label in ("Anti-Slop", "Ruff F"):
            self.assertEqual(extra["by_cause"]["name"][label],
                             dict(detected=1, missed=1, false_alarms=0, clear=1, missing=0, incomplete=1))
            self.assertEqual(extra["counts"][label]["detected_and_clear"], 0)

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
