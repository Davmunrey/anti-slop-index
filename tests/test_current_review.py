# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Keep the first review template on one fixed workflow with minimal permissions."""
import os
import re
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from test_pr_context import BASE, HEAD, Repository
from test_pr_scan import blob, entry, snapshot

from scorer import pr_bot, pr_comment, pr_scan, verify
from scorer.business import MANIFEST

EXAMPLES = Path(__file__).resolve().parents[1] / "examples/pr-review"


class CurrentReview(unittest.TestCase):
    def test_only_the_revision_differs_from_the_release_template(self):
        template = (EXAMPLES / "current-review.yml").read_text(encoding="utf-8")
        release = (EXAMPLES / "anti-slop.yml").read_text(encoding="utf-8")
        call = "Davmunrey/anti-slop-index/.github/workflows/review.yml@"
        pins = re.findall(re.escape(call) + r"([a-f0-9]{40})$", template, re.MULTILINE)
        self.assertEqual(len(pins), 1)
        self.assertGreater(len(set(pins[0])), 1)
        self.assertEqual(re.sub(r"@v\d+\.\d+\.\d+$", "@" + pins[0], release, flags=re.MULTILINE), template)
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

    def test_checkout_explains_the_threshold_in_both_review_surfaces(self):
        root = EXAMPLES.parents[1]
        shipping = "examples/pr-review/checkout/shipping.ts"
        cart = "examples/pr-review/checkout/cart.ts"
        pricing = "examples/pr-review/checkout/pricing.py"
        base = {path: (root / path).read_bytes() for path in (shipping, cart, pricing, MANIFEST)}
        old = base[shipping].decode().splitlines()[4]
        self.assertIn(" >= ", old)
        for operator, broken in ((" > ", True), (" >=  ", False)):
            with self.subTest(broken=broken):
                new = old.replace(" >= ", operator)
                data = base[shipping].replace(old.encode(), new.encode())
                repo = Repository(base, {**base, shipping: data})
                tree = repo.get(f"git/trees/{HEAD}?recursive=1")["tree"]
                sha = next(row["sha"] for row in tree if row["path"] == shipping)
                change = {**entry(shipping, sha=sha), "additions": 1, "deletions": 1,
                          "patch": f"@@ -5 +5 @@\n-{old}\n+{new}"}
                event = {**snapshot(1, HEAD), "base": {"sha": BASE}}
                get = Mock(side_effect=[event, [change], blob(data), *repo.trees.values(), event])
                with patch.object(verify, "check_js", return_value=[]):
                    report = pr_scan.scan(get, 7, read_many=repo.many, with_context=True, expected=HEAD)
                self.assertEqual(report["context"]["examples"], 3)
                self.assertNotIn("error", report["context"])
                outcomes = [row["result"] for row in report["context"]["base_examples"]]
                self.assertEqual(outcomes, ["match", "mismatch" if broken else "match", "match"])
                findings = report["files"][0]["findings"]
                self.assertEqual([(i["rule"], i["line"]) for i in findings], [("LOGIC001", 5)] if broken else [])
                self.assertEqual(pr_comment.needs_review(report), broken)
                with patch.dict(os.environ, GITHUB_REPOSITORY="example/shop"):
                    summary = "\n".join(pr_bot._summary_rows(report))
                for body in (pr_comment.render(report, 7, "example/shop"), summary):
                    self.assertIn("**Why this result**", body)
                    self.assertIn("**Why it matters**", body)
                    self.assertIn(f"example/shop/blob/{HEAD}/{cart}#L3", body)
                    self.assertEqual("LOGIC001" in body, broken)
                    self.assertEqual("exact threshold" in body, broken)
                    self.assertNotIn("totalCents", body)
