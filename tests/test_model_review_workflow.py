# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""The free model review must run reviewed code and keep pull request runs off a team's own runner."""
import re
import unittest
from pathlib import Path

from test_workflows import job, workflow


class ModelReviewWorkflow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = workflow("model-review")
        cls.scan = job(cls.source, "scan")
        cls.comment = job(cls.source, "comment")

    def test_both_jobs_check_out_the_pinned_scorer_without_credentials(self):
        # The same reviewed commit as the static review, so a caller never runs its own or a pull request's code.
        pin = re.search(r"\n          ref: ([0-9a-f]{40})\n", job(workflow("review"), "scan"))[1]
        for name, body in (("scan", self.scan), ("comment", self.comment)):
            with self.subTest(job=name):
                steps = body.split("steps:", 1)[1]
                # One checkout, so no second step can fetch other code under the same job.
                self.assertEqual(steps.count("actions/checkout@"), 1)
                checkout = steps.split("- uses: actions/checkout@", 1)[1].split("\n      - ", 1)[0]
                self.assertIn("repository: Davmunrey/anti-slop-index\n", checkout)
                self.assertIn(f"ref: {pin}\n", checkout)
                self.assertIn("persist-credentials: false", checkout)
                self.assertIn("sparse-checkout: scorer", checkout)
                self.assertNotIn("github.event.pull_request.head", steps)
                self.assertNotIn("default_branch", steps)

    def test_other_repositories_can_call_it_with_the_same_inputs(self):
        trigger = self.source.split("\n  workflow_call:\n", 1)[1].split("\n  workflow_dispatch:\n", 1)[0]
        for name in ("pull_number", "model"):
            with self.subTest(input=name):
                entry = trigger.split(f"\n      {name}:\n", 1)[1].split("type: string", 1)[0]
                self.assertIn("required: false", entry)
                self.assertIn("default: ''", entry)
        self.assertNotIn("secrets:", trigger)
        # The caller's event decides when it runs, so the same draft, fork and author checks apply.
        self.assertIn("inputs.pull_number", self.scan.split("PR_NUMBER:", 1)[1].split("\n", 1)[0])
        self.assertIn("inputs.model", self.scan.split("MODEL:", 1)[1].split("\n", 1)[0])

    def test_automatic_runs_skip_drafts_forks_and_dependabot(self):
        condition = self.scan.split("if: >-", 1)[1].split("runs-on:", 1)[0]
        self.assertIn("!github.event.pull_request.draft", condition)
        self.assertIn("github.event.pull_request.head.repo.full_name == github.repository", condition)
        self.assertIn("github.actor != 'dependabot[bot]'", condition)
        self.assertIn("contains(fromJSON('[\"OWNER\",\"MEMBER\",\"COLLABORATOR\"]')", condition)

    def test_pull_request_runs_stay_on_a_github_runner(self):
        runner = re.search(r"\n    runs-on: (.+)", self.scan).group(1)
        self.assertEqual(runner, "${{ github.event_name != 'pull_request' && vars.ANTI_SLOP_MODEL_RUNNER || "
                                 "'ubuntu-latest' }}")
        self.assertIn("GPU: ${{ github.event_name != 'pull_request' && vars.ANTI_SLOP_MODEL_GPU || '' }}", self.scan)
        self.assertRegex(self.comment, r"\n    runs-on: ubuntu-latest\n")

    def test_automatic_runs_never_reason_or_load_the_model_of_the_gpu(self):
        enabled = "github.event_name != 'pull_request' && vars.ANTI_SLOP_MODEL_REASON == 'true'"
        self.assertIn(f"MODEL_REASON: ${{{{ {enabled} }}}}", self.scan)
        self.assertIn(f"MODEL_SAMPLES: ${{{{ {enabled} && '1' || '3' }}}}", self.scan)
        self.assertIn(f"CONTEXT: ${{{{ {enabled} && '32768' || '16384' }}}}", self.scan)
        self.assertEqual(self.scan.count("(github.event_name != 'pull_request' || vars.ANTI_SLOP_MODEL_REASON != "
                                         "'true') && vars.ANTI_SLOP_MODEL || 'qwen3:14b'"), 2)

    def test_only_the_comment_job_can_write_and_inputs_reach_shell_through_env(self):
        self.assertIn("pull-requests: read", self.scan)
        self.assertNotIn("write", self.scan.split("permissions:", 1)[1].split("outputs:", 1)[0])
        self.assertIn("pull-requests: write", self.comment)
        self.assertNotIn("ANTI_SLOP_MODEL_RUNNER", self.comment)
        blocks = re.findall(r"run: \|\n((?:          .*\n)+)", self.source)
        self.assertGreaterEqual(len(blocks), 2)
        lines = re.findall(r"\n +run: (?!\|)(.+)", self.source)
        self.assertGreaterEqual(len(lines), 1)
        for block in blocks + lines:
            self.assertNotIn("${{", block)

    def test_empty_arrays_work_on_old_bash(self):
        self.assertIn('${skip[@]+"${skip[@]}"}', self.scan)
        self.assertNotIn('"${skip[@]}"\n', self.scan)


    def test_the_caller_template_uses_the_release_and_can_only_comment(self):
        root = Path(__file__).resolve().parents[1]
        version = re.search(r'^version = "([0-9.]+)"$', (root / "pyproject.toml").read_text(encoding="utf-8"), re.M)[1]
        template = (root / "examples/pr-review/model-review.yml").read_text(encoding="utf-8")
        events, jobs = template.split("\njobs:\n")
        self.assertIn("\n  pull_request:\n    types: [opened, reopened, ready_for_review, synchronize]\n", events)
        self.assertIn("\n  issue_comment:\n", events)
        self.assertIn("\npermissions: {}\n", events)
        self.assertEqual(jobs.splitlines(), [
            "  review:", "    permissions:", "      contents: read", "      pull-requests: write",
            f"    uses: Davmunrey/anti-slop-index/.github/workflows/model-review.yml@v{version}",
        ])
        for forbidden in ("pull_request_target", "secrets:", "checkout", "run:", "steps:"):
            self.assertNotIn(forbidden, template)
        # The guide shows the same file, so a copy from either place is the same.
        self.assertIn(template, (root / "examples/pr-review/model-review.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
