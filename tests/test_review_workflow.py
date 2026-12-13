# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""The public reviewer must run only pinned code, including when a fork opens a PR."""
import re
import unittest
from pathlib import Path

FLOW = (Path(__file__).resolve().parents[1] / ".github/workflows/review.yml").read_text(encoding="utf-8")


class Workflow(unittest.TestCase):
    def test_only_the_publisher_can_write_and_does_not_run_tools(self):
        jobs, result = FLOW.split("\n  review-result:\n")
        self.assertIn("permissions: {}", result)
        self.assertNotIn("uses:", result)
        self.assertNotIn(": write", result)
        scan, publish = jobs.split("\n  comment:\n")
        self.assertIn("permissions: {}", scan)
        self.assertIn("pull-requests: read", scan)
        self.assertNotIn(": write", scan)
        self.assertIn("needs: scan", publish)
        self.assertIn("pull-requests: write", publish)
        self.assertEqual(publish.count("run:"), 1)
        self.assertIn("run: python3 -m scorer.pr_bot publish", publish)
        self.assertNotIn("secrets.", FLOW)

    def test_checkout_is_fixed_and_never_uses_pull_request_code(self):
        pins = re.findall(r"ref: ([0-9a-f]{40})\n", FLOW)
        self.assertEqual(len(pins), 2)
        self.assertEqual(pins[0], pins[1])
        guide = (Path(__file__).resolve().parents[1] / "examples/pr-review/README.md").read_text(encoding="utf-8")
        self.assertIn(f"git+https://github.com/Davmunrey/anti-slop-index@{pins[0]} ", guide)
        self.assertEqual(FLOW.count("repository: Davmunrey/anti-slop-index"), 2)
        self.assertEqual(FLOW.count("persist-credentials: false"), 2)
        self.assertEqual(len(re.findall(r"uses: actions/checkout@[a-f0-9]{40}", FLOW)), 2)
        self.assertNotIn(".head.sha", FLOW)
        self.assertNotIn("pull_request_target", FLOW)
        self.assertIn("github.event.pull_request.head.repo.full_name == github.repository", FLOW)
        self.assertNotIn("secrets: inherit", FLOW)
        self.assertNotIn("run: ${{", FLOW)

    def test_commands_are_exact_and_limited_to_pr_authors_and_maintainers(self):
        self.assertIn("github.event.issue.pull_request &&", FLOW)
        self.assertIn("github.event.issue.state == 'open'", FLOW)
        self.assertIn("github.event.comment.user.login == github.event.issue.user.login", FLOW)
        self.assertIn("github.event.comment.author_association", FLOW)
        self.assertIn("github.event.comment.body == '@anti-slop review'", FLOW)
        self.assertIn("github.event.comment.body == '/anti-slop review'", FLOW)
        self.assertNotIn("contains(github.event.comment.body", FLOW)

    def test_question_labels_are_fixed_and_never_come_from_free_text(self):
        scan, publish = FLOW.split("\n  comment:\n")
        gate, step = scan.split("        id: inspect\n")
        env, commands = step.split("        run: |")
        self.assertIn("REVIEW_QUESTION:", env)
        self.assertIn("github.event_name == 'issue_comment' &&", env)
        for label in ("explain", "tests", "coverage"):
            match = f"github.event.comment.body == '/anti-slop {label}'"
            self.assertIn(match, gate)
            self.assertIn(f"{match} && '{label}'", env)
        self.assertEqual(env.count("github.event.comment.body"), 3)
        self.assertIn("|| '' }}", env)
        self.assertNotIn("github.event.comment.body", commands + publish)
        self.assertNotIn("REVIEW_QUESTION", publish)

    def test_auto_review_includes_drafts_and_forks_and_requires_a_result(self):
        scan, rest = FLOW.split("\n  comment:\n")
        publish, result = rest.split("\n  review-result:\n")
        self.assertNotIn("pull_request.draft", scan)
        self.assertNotIn("head.repo.full_name", scan)
        self.assertIn("github.event_name == 'pull_request' ||", scan)
        self.assertIn("head.repo.full_name == github.repository", publish)
        self.assertIn("github.actor != 'dependabot[bot]'", publish)
        self.assertIn("needs: [scan, comment]", result)
        self.assertIn("if: always()", result)
        self.assertIn('os.environ["SCAN"] != "success"', result)
        self.assertIn('os.environ["COMMENT"] != "success"', result)
        self.assertIn('report.get("needs_review") is not False', result)
        self.assertIn('print(report["body"], file=summary)', result)
        self.assertIn('GITHUB_STEP_SUMMARY', result)
        self.assertIn("github.actor == 'dependabot[bot]'", result)
        self.assertNotIn("GH_TOKEN", result)

    def test_comparison_is_manual_and_only_the_trusted_scanner_runs(self):
        comparison = (Path(__file__).resolve().parents[1] / ".github/workflows/compare-prs.yml").read_text()
        trigger, jobs = comparison.split("\njobs:\n")
        self.assertIn("workflow_dispatch:", trigger)
        self.assertNotIn("pull_request:", trigger)
        self.assertNotIn("pull_request_target", comparison)
        self.assertIn("permissions: {}", trigger)
        self.assertEqual(trigger.count("required: true"), 2)
        self.assertIn("contents: read", jobs)
        self.assertIn("pull-requests: read", jobs)
        self.assertNotIn(": write", jobs)
        self.assertNotIn("secrets.", comparison)
        self.assertIn("persist-credentials: false", jobs)
        self.assertIn("repository: Davmunrey/anti-slop-index", jobs)
        self.assertEqual(re.findall(r"ref: ([0-9a-f]{40})\n", jobs), re.findall(r"ref: ([0-9a-f]{40})\n", FLOW)[:1])
        self.assertEqual(len(re.findall(r"uses: actions/checkout@[a-f0-9]{40}", jobs)), 1)
        self.assertIn("LEFT_PR: ${{ inputs.left_pr }}", jobs)
        self.assertIn("RIGHT_PR: ${{ inputs.right_pr }}", jobs)
        self.assertEqual(jobs.count("inputs."), 2)
        self.assertEqual(jobs.count("github.token"), 1)
        self.assertIn("from scorer.pair_actions import main", jobs)
        self.assertNotIn("advise", jobs)

    def test_weekly_refresh_requests_a_review_using_the_trusted_default_branch(self):
        refresh = (Path(__file__).resolve().parents[1] / ".github/workflows/refresh.yml").read_text(encoding="utf-8")
        self.assertIn("steps.pr.outputs.pull-request-number", refresh)
        self.assertIn('gh workflow run review.yml --repo "$GITHUB_REPOSITORY" --ref main -f pull_number="$PR_NUMBER"', refresh)
        self.assertIn("workflow_dispatch:", FLOW)
        self.assertEqual(FLOW.count("|| inputs.pull_number"), 3)
