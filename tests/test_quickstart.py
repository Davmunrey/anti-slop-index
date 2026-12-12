# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Keep the public setup example and its evidence consistent with the release."""
import re
from pathlib import Path
import unittest

from scorer.verify_markup import parse_xml

ROOT = Path(__file__).resolve().parents[1]


class Quickstart(unittest.TestCase):
    def test_examples_link_to_pinned_code_and_describe_what_triggers_a_review(self):
        flow = (ROOT / "examples/pr-review/anti-slop.yml").read_text(encoding="utf-8")
        self.assertRegex(flow, r"uses: Davmunrey/anti-slop-index/\.github/workflows/review.yml@v[0-9]+\.[0-9]+\.[0-9]+\n")
        self.assertIn("pull_request:", flow)
        self.assertIn("issue_comment:", flow)
        self.assertNotIn("pull_request_target", flow)
        self.assertNotIn("secrets:", flow)
        self.assertNotIn("checkout", flow)
        self.assertIn("pull-requests: write", flow)
        guide = (ROOT / "examples/pr-review/README.md").read_text(encoding="utf-8")
        for text in ("fork", "anti-slop.yml", "@anti-slop review", "/anti-slop review"):
            self.assertIn(text, guide)

    def test_readme_illustrations_and_pr_example_exist(self):
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        for name in ("banner", "checks"):
            for theme in ("light", "dark"):
                path = f"assets/{name}-{theme}.svg"
                self.assertIn(path, text)
                with (ROOT / path).open("rb") as stream:
                    raw = stream.read(2 * 1024 * 1024 + 1)
                self.assertLessEqual(len(raw), 2 * 1024 * 1024)
                svg = parse_xml(raw.decode("utf-8"))
                self.assertEqual(svg.tag, "{http://www.w3.org/2000/svg}svg")
                self.assertTrue(svg.findtext("{*}title"))
                self.assertIsNone(svg.find(".//{*}script"))
        for photo in ("estimate", "collection"):
            path = f"assets/{photo}.jpg"
            self.assertIn(path, text)
            self.assertEqual((ROOT / path).read_bytes()[:3], b"\xff\xd8\xff")
        for name, expression in (("before", "discount"), ("after", "discount_cents")):
            lines = (ROOT / f"examples/pr-review/{name}.py").read_text(encoding="utf-8").splitlines()
            self.assertEqual(lines[4][25:], expression)
            self.assertIn(lines[4], text)

    def test_guides_are_in_sync_with_the_packaged_version(self):
        metadata = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
        version = re.search(r'^version = "(.+)"', metadata, re.M).group(1)
        template = (ROOT / "examples/pr-review/anti-slop.yml").read_text(encoding="utf-8")
        self.assertIn(f"review.yml@v{version}", template)
        for path in ["README.md", "examples/project-guides/README.md"]:
            text = (ROOT / path).read_text(encoding="utf-8")
            self.assertIn(f"anti-slop-index@v{version}", text)
            for cmd in ("slop-web init", "slop-code init"):
                self.assertIn(cmd, text)
