# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Keep the first review template on one fixed workflow with minimal permissions."""
import re
import unittest
from pathlib import Path

EXAMPLES = Path(__file__).resolve().parents[1] / "examples/pr-review"


class CurrentReview(unittest.TestCase):
    def test_only_the_revision_differs_from_the_release_template(self):
        template = (EXAMPLES / "current-review.yml").read_text(encoding="utf-8")
        release = (EXAMPLES / "anti-slop.yml").read_text(encoding="utf-8")
        call = "Davmunrey/anti-slop-index/.github/workflows/review.yml@"
        pins = re.findall(re.escape(call) + r"([a-f0-9]{40})$", template, re.M)
        self.assertEqual(len(pins), 1)
        self.assertGreater(len(set(pins[0])), 1)
        self.assertEqual(re.sub(r"@v\d+\.\d+\.\d+$", "@" + pins[0], release, flags=re.M), template)
        guide = (EXAMPLES / "first-review.md").read_text(encoding="utf-8")
        self.assertIn(f"/blob/{pins[0]}/.github/workflows/review.yml", guide)
        homepage = (EXAMPLES.parents[1] / "docs/index.html").read_text(encoding="utf-8")
        self.assertIn(f"/blob/{pins[0]}/.github/workflows/review.yml", homepage)

    def test_local_install_and_impact_smoke_test_use_the_homepage_revision(self):
        guide = (EXAMPLES / "first-review.md").read_text(encoding="utf-8")
        source = "git+https://github.com/Davmunrey/anti-slop-index@"
        pins = re.findall(re.escape(source) + r"([a-f0-9]{40})\s", guide)
        self.assertEqual(len(pins), 1)
        command = (f"github:Davmunrey/anti-slop-index#{pins[0]} code compare "
                   "--base HEAD~1 --head HEAD --impact --history")
        self.assertIn('slop-code compare --base "$base" --head HEAD --impact --history', guide)
        for path in ("docs/index.html", ".github/workflows/ci.yml"):
            with self.subTest(path=path):
                self.assertIn(command, (EXAMPLES.parents[1] / path).read_text(encoding="utf-8"))

    def test_only_the_review_job_can_post_a_comment(self):
        template = (EXAMPLES / "current-review.yml").read_text(encoding="utf-8")
        events, jobs = template.split("\njobs:\n")
        self.assertIn("\n  pull_request:\n", events)
        self.assertIn("\n  issue_comment:\n", events)
        self.assertIn("\npermissions: {}\n", events)
        self.assertEqual(jobs.split("    uses: ")[0].splitlines(), [
            "  review:", "    permissions:", "      contents: read", "      pull-requests: write",
        ])
        self.assertEqual(template.count(": write"), 1)
        for forbidden in ("pull_request_target", "secrets:", "checkout", "run:", "steps:"):
            self.assertNotIn(forbidden, template)
