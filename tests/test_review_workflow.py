# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""The public reviewer must run only pinned code, including when a fork opens a PR."""
import re
import unittest
from pathlib import Path

FLOW = (Path(__file__).resolve().parents[1] / ".github/workflows/review.yml").read_text(encoding="utf-8")


class Workflow(unittest.TestCase):
    def test_only_the_publisher_can_write_and_does_not_run_tools(self):
        scan, publish = FLOW.split("\n  comment:\n")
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
