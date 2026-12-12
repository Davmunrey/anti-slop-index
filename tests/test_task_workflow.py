# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Run the example workflow's shell step against the two published docs trials."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / "examples/task-review/task-review.yml"
TRIALS = ROOT / "evals/results/2026-12-12-docs-review"


class TaskWorkflow(unittest.TestCase):
    def run_step(self, data):
        # The example ends with a single literal shell block. Test the actual
        # snippet people copy, with the two checkouts laid out as in Actions.
        lines = WORKFLOW.read_text(encoding="utf-8").splitlines()
        [start] = [i for i, line in enumerate(lines) if line.strip() == "run: |"]
        block = lines[start + 1:]
        self.assertTrue(block and all(not line or line.startswith(" " * 10) for line in block))
        script = "\n".join(line[10:] for line in block)
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp).resolve()
            checker = workspace / "tool/evals/check_outcomes.py"
            checker.parent.mkdir(parents=True)
            shutil.copyfile(ROOT / "evals/check_outcomes.py", checker)
            (workspace / "project").mkdir()
            (workspace / "project/outcomes.json").write_bytes(data)
            summary = workspace / "step summary.md"
            summary.touch()
            result = subprocess.run(
                ["bash", "-eo", "pipefail", "-c", script], cwd=workspace,
                env={"PATH": os.environ["PATH"], "GITHUB_STEP_SUMMARY": str(summary)},
                capture_output=True, text=True, timeout=15,
            )
            return result, summary.read_text(encoding="utf-8")

    def test_regression_reaches_the_summary_even_when_the_step_fails(self):
        result, summary = self.run_step((TRIALS / "outcomes-1.json").read_bytes())
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("| `error` | `ready-before-retry` | 3 | 1 |", summary)
        self.assertIn("47/48", summary)

    def test_revision_passes_all_checks(self):
        result, summary = self.run_step((TRIALS / "outcomes-2.json").read_bytes())
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("72/72", summary)

    def test_invalid_input_cannot_report_success(self):
        result, summary = self.run_step(b'[{"case":')
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn("Checks passed", summary)
