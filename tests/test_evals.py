# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Tests for the eval runner. Run with: python3 -m unittest discover -s tests"""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "evals"))
sys.path.insert(0, str(ROOT / "scorer"))

import run_evals  # noqa: E402


def result(prompt, arm, run, score, size=100):
    return {"domain": "writing", "id": prompt, "arm": arm, "run": run, "score": score, "size": size}


class SummaryTable(unittest.TestCase):
    def test_one_run_prints_plain_scores(self):
        table = run_evals.summarize([result("a", "baseline", 1, 4.0), result("a", "skill", 1, 1.0)])
        self.assertIn("| writing | a | 4.0 | 1.0 | -3.0 | 100 to 100 |", table)
        self.assertIn("**4.0**", table)
        self.assertNotIn(" to 4.0)", table)

    def test_several_runs_print_the_lowest_and_highest_run(self):
        rows = [result("a", "baseline", 1, 2.0), result("a", "baseline", 2, 6.0),
                result("a", "skill", 1, 0.0), result("a", "skill", 2, 1.0),
                result("b", "baseline", 1, 0.0), result("b", "baseline", 2, 0.0),
                result("b", "skill", 1, 0.0), result("b", "skill", 2, 3.0)]
        table = run_evals.summarize(rows)
        self.assertIn("| writing | a | 4.0 (2.0 to 6.0) | 0.5 (0.0 to 1.0) | -3.5 |", table)
        # The area row gives the mean of the prompts and the range of the per-run means.
        self.assertIn("**2.0 (1.0 to 3.0)** | **1.0 (0.0 to 2.0)** | **-1.0**", table)

    def test_a_prompt_with_a_missing_arm_is_reported_as_failed(self):
        table = run_evals.summarize([result("a", "baseline", 1, 4.0)])
        self.assertIn("| writing | a | failed | failed | | |", table)


class SavedReplies(unittest.TestCase):
    def test_paths_are_relative_and_notices_are_kept(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "writing").mkdir()
            (folder / "writing" / "a.skill.1.md").write_text(
                "Our [customer name] team grew the business last year.\n", encoding="utf-8")
            (folder / "writing" / "notes.md").write_text("Not a reply.\n", encoding="utf-8")
            [entry] = run_evals.score_saved(folder)
        self.assertEqual(entry["file"], "writing/a.skill.1.md")
        self.assertEqual(entry["score"], 0.0)
        self.assertEqual(entry["notices"], ["W022 x1"])


class Jobs(unittest.TestCase):
    def test_an_area_can_set_its_own_neutral_instruction(self):
        class Args:
            only, runs = None, 1
        jobs = run_evals.build_jobs(["chat-style", "writing"], Args)
        chat = {j["arm"]: j["system"] for j in jobs if j["domain"] == "chat-style"}
        writing = {j["arm"]: j["system"] for j in jobs if j["domain"] == "writing"}
        self.assertEqual(chat["baseline"], "You are a helpful assistant.")
        self.assertTrue(chat["skill"].startswith("You are a helpful assistant.\n\n"))
        self.assertEqual(writing["baseline"], run_evals.BASE_SYSTEM)
        self.assertTrue(writing["skill"].startswith(run_evals.BASE_SYSTEM + "\n\n"))


if __name__ == "__main__":
    unittest.main()
