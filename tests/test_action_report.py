# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Check Action reporting in process with isolated runner files and a local scorer."""
import io
import json
import os
import runpy
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SCORER = ROOT / "scorer" / "slop_score.py"
sys.path.insert(0, str(ROOT / "scripts"))
import action_report  # noqa: E402


class ActionReport(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.summary = self.root / "summary"
        self.output = self.root / "output"
        env = patch.dict(os.environ, {
            "RUNNER_TEMP": str(self.root),
            "GITHUB_STEP_SUMMARY": str(self.summary),
            "GITHUB_OUTPUT": str(self.output),
        }, clear=True)
        env.start()
        self.addCleanup(env.stop)
        # main() puts the bundled scorer first in the module search path.
        search = patch.object(sys, "path", sys.path.copy())
        search.start()
        self.addCleanup(search.stop)

    def invoke(self, **inputs):
        log, errors = io.StringIO(), io.StringIO()
        with patch.dict(os.environ, inputs), redirect_stdout(log), redirect_stderr(errors):
            status = action_report.main(SCORER)
        self.assertEqual(errors.getvalue(), "")
        return status, log.getvalue()

    def test_paths_stay_separate_from_options(self):
        self.assertEqual(action_report.arguments(), ["--json", "--", "."])
        os.environ["SLOP_PATHS"] = "one.md\ntwo.md  [draft].md"
        self.assertEqual(action_report.arguments()[2:], ["one.md", "two.md", "[draft].md"])
        os.environ.update(SLOP_PATHS='["release notes.md", "--top"]', SLOP_DOMAIN="writing",
                          SLOP_MAX="0", SLOP_IGNORE="W001, W002\nW003", SLOP_SINCE="HEAD")
        self.assertEqual(action_report.arguments(), [
            "--json", "--domain=writing", "--max-score=0", "--changed-since=HEAD",
            "--ignore-rule=W001", "--ignore-rule=W002", "--ignore-rule=W003",
            "--", "release notes.md", "--top",
        ])

    def test_invalid_inputs_stop_before_loading_the_scorer(self):
        cases = [{"SLOP_PATHS": value} for value in ("", "[]", '["a", null]', '["x"', '[""]',
                                                    json.dumps(["a\0b"]))]
        cases.extend({"SLOP_MAX": value} for value in ("-1", "nan", "inf", "unknown"))
        cases.extend([{"SLOP_SINCE": "-v"}, {"SLOP_SARIF": "yes"}])
        with patch.object(runpy, "run_path") as loader:
            for case in cases:
                with self.subTest(case=case):
                    status, log = self.invoke(**case)
                    self.assertEqual(status, 2)
                    self.assertIn("Invalid Action input", log)
                    self.assertFalse(self.output.exists())
            loader.assert_not_called()

    def test_ranked_findings_and_notices_show_lines_without_excerpts(self):
        hit = {"id": "W001", "hits": 2, "title": "Opener", "weighted": 2,
               "examples": [{"line": 2, "text": "first excerpt"}, {"line": 7, "text": "second excerpt"}]}
        notice = {"id": "C001", "hits": 1, "title": "Note", "examples": [{"line": 8, "text": "third excerpt"}]}
        rows = [
            dict(file="one.py", domain="code", size=1, unit="lines", score=0, findings=[], notices=[notice]),
            dict(file="café.md", domain="writing", size=22, unit="words", score=10, findings=[hit], notices=[]),
        ]
        self.assertEqual(action_report.describe(rows).splitlines(), [
            '"café.md"  [writing]  22 words  score 10 per 1,000 words',
            '  W001  x2  Opener  L2, L7',
            '"one.py"  [code]  1 line  score 0 per 100 lines',
            '  C001  x1  Note (not scored)  L8',
        ])

    def test_publish_bounds_multibyte_summary_and_preserves_full_log(self):
        self.summary.write_text("Earlier step\n", encoding="utf-8")
        text = "notes````.md\n" + "é" * 460_000 + "end of report"
        log = io.StringIO()
        with redirect_stdout(log):
            action_report.publish(text)
        token = log.getvalue().splitlines()[0].split("::")[-1]
        self.assertRegex(token, r"^[0-9a-f]{48}$")
        self.assertEqual(log.getvalue(), f"::stop-commands::{token}\n{text}\n::{token}::\n")
        summary = self.summary.read_text(encoding="utf-8")
        self.assertTrue(summary.startswith("Earlier step\n### Slop score"))
        self.assertLess(len(summary.encode("utf-8")), 1024 * 1024)
        self.assertEqual(summary.count("```"), 2)
        self.assertNotIn("end of report", summary)
        self.assertTrue(summary.endswith("See the step log for the full report.\n```\n"))

    def test_gate_failure_keeps_outputs_and_sarif_but_omits_source(self):
        source = self.root / "release notes.py"
        source.write_text("DEBUG = True  # OrchardPrivate\n", encoding="utf-8")
        paths = json.dumps([str(source), str(self.root / "missing.py")])
        status, log = self.invoke(SLOP_PATHS=paths, SLOP_MAX="0", SLOP_SARIF=" True ", SLOP_IGNORE="P001")
        self.assertEqual(status, 1)
        values = dict(line.split("=", 1) for line in self.output.read_text(encoding="utf-8").splitlines())
        self.assertEqual(values["files-scored"], "1")
        self.assertGreater(float(values["worst-score"]), 0)
        report = Path(values["sarif-file"])
        self.assertEqual(report.parent.parent, self.root)
        sarif = report.read_text(encoding="utf-8")
        self.assertIn("P004", [row["ruleId"] for row in json.loads(sarif)["runs"][0]["results"]])
        summary = self.summary.read_text(encoding="utf-8")
        self.assertNotIn("OrchardPrivate", log + summary + sarif)
        for part in ("[code]", "[shipping]", "Ignored rules: P001", "Score above the limit of 0.", "skipped"):
            self.assertIn(part, summary)

    def test_changed_files_with_no_matches_publish_zero_outputs(self):
        def score(args, *, sarif_path):
            self.assertEqual(args, ["--json", "--changed-since=main", "--", "."])
            self.assertIsNone(sarif_path)
            print("[]")
            return 0

        with patch.object(runpy, "run_path", return_value={"main": score}):
            status, log = self.invoke(SLOP_SINCE="main")
        self.assertEqual(status, 0)
        self.assertIn("Only lines added or changed since main count.", log)
        self.assertIn("Nothing to score.", log)
        self.assertEqual(self.output.read_text(encoding="utf-8"), "files-scored=0\nworst-score=0\nsarif-file=\n")

    def test_cli_reports_scorer_usage_errors_without_writing_outputs(self):
        script = str(ROOT / "scripts" / "action_report.py")
        os.environ["SLOP_DOMAIN"] = "unknown-area"
        log = io.StringIO()
        with patch.object(sys, "argv", [script, str(SCORER)]), redirect_stdout(log), self.assertRaises(SystemExit) as exc:
            runpy.run_path(script, run_name="__main__")
        self.assertEqual(exc.exception.code, 2)
        self.assertIn("unknown domain", log.getvalue())
        self.assertFalse(self.output.exists())
