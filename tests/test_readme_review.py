# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Keep the published README comparison reproducible."""
from pathlib import Path
import unittest

from scorer import slop_score

SAMPLES = Path(__file__).resolve().parents[1] / "examples" / "readme-review"


class ReadmeReviewTests(unittest.TestCase):
    def test_examples_keep_the_same_scores_and_claims(self):
        guide = (SAMPLES / "README.md").read_text(encoding="utf-8")
        for name, score, rules in [("draft", 20.0, {"W006", "W007"}), ("vague", 0.0, set()),
                                   ("edit", 0.0, set())]:
            with self.subTest(name=name):
                sample = (SAMPLES / (name + ".md")).read_text(encoding="utf-8")
                result = slop_score.score_text(sample, "writing")
                self.assertEqual(result["score"], score)
                self.assertEqual({row["id"] for row in result["findings"]}, rules)
                self.assertIn(f"]({name}.md)", guide)
                if name != "draft":
                    self.assertIn(sample.split("\n\n")[1].strip() + f" | {score:.1f} |", guide)

    def test_the_example_command_matches_the_quickstart(self):
        guide = (SAMPLES / "README.md").read_text(encoding="utf-8")
        command = next(line for line in guide.splitlines() if line.startswith("uvx "))
        self.assertIn(command, (SAMPLES / "edit.md").read_text(encoding="utf-8"))
        self.assertIn(command, (SAMPLES.parents[1] / "README.md").read_text(encoding="utf-8"))
