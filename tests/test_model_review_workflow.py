# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""The free model review must run reviewed code and keep pull request runs off a team's own runner."""
import re
import unittest

from test_workflows import job, workflow


class ModelReviewWorkflow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = workflow("model-review")
        cls.scan = job(cls.source, "scan")
        cls.comment = job(cls.source, "comment")

    def test_both_jobs_check_out_the_default_branch_without_credentials(self):
        for name, body in (("scan", self.scan), ("comment", self.comment)):
            with self.subTest(job=name):
                self.assertIn("ref: ${{ github.event.repository.default_branch }}", body)
                self.assertIn("persist-credentials: false", body)
                self.assertNotIn("github.event.pull_request.head", body.split("steps:", 1)[1])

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


if __name__ == "__main__":
    unittest.main()
