# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Tests for the read-only paired result analysis."""
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "evals"))

import analyze  # noqa: E402

MAIN_RUN = ROOT / "evals/results/2026-12-08-sonnet-3runs"


def result(pid, arm, score, run=1, size=100):
    return {"domain": "writing", "id": pid, "arm": arm, "run": run, "score": score,
            "size": size, "ext": "md", "file": f"writing/{pid}.{arm}.{run}.md"}


def save(folder, rows):
    (folder / "results.json").write_text(json.dumps(rows), encoding="utf-8")


class PairedAnalysis(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)

    def test_published_run_reproduces_the_readme(self):
        report = analyze.analyze(MAIN_RUN, set())
        self.assertEqual(report["totals"], {"lower": 21, "equal": 13, "higher": 0,
                                            "pairs": 102, "all_zero": 13})
        self.assertEqual(set(a["unit"] for a in report["areas"]), {"words", "lines"})
        self.assertIn("21, equal for 13 and higher for 0", analyze.markdown(report))

    def test_average_runs_first_then_give_each_prompt_one_vote(self):
        rows = [result("a", "baseline", 6), result("a", "skill", 0),
                result("a", "baseline", 2, 2), result("a", "skill", 0, 2),
                result("b", "baseline", 0), result("b", "skill", 2, size=180)]
        save(self.folder, rows)
        report = analyze.analyze(self.folder, set())
        save(self.folder, rows[::-1])
        self.assertEqual(report, analyze.analyze(self.folder, set()))
        [area] = report["areas"]
        self.assertEqual(area["change"], -1)
        self.assertEqual(area["size_after"], 140)
        self.assertEqual(area["interval"], [-4, 2])
        self.assertEqual([p["outcome"] for p in area["prompts"]], ["lower", "higher"])

    def test_a_nonzero_tie_is_distinct_from_an_all_zero_prompt(self):
        save(self.folder, [result("a", "baseline", 0.3), result("a", "skill", 0.4),
                           result("a", "baseline", 0.2, 2), result("a", "skill", 0.1, 2)])
        [area] = analyze.analyze(self.folder, set())["areas"]
        self.assertIsNone(area["interval"])
        self.assertEqual(area["equal"], 1)
        self.assertEqual(area["all_zero"], 0)

    def test_json_is_parseable_and_filtered(self):
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(analyze.main([str(MAIN_RUN), "--domain", "writing", "--json"]), 0)
        [area] = json.loads(output.getvalue())["areas"]
        self.assertEqual(area["area"], "writing")
        self.assertEqual(area["pairs"], 18)
        self.assertNotIn("hits", area)

    def test_reject_incomplete_failed_duplicate_and_malformed_pairs(self):
        base, skill = result("a", "baseline", 2), result("a", "skill", 0)
        for rows in ([base], [base, skill, skill], [base, dict(skill, run=2)],
                     [base, dict(skill, error="timeout")], [base, dict(skill, score=float("nan"))],
                     [base, dict(skill, ext="js")], [base, dict(skill, size=-1)],
                     [dict(base, prompt="Hello"), dict(skill, prompt="Goodbye")]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                save(self.folder, rows)
                analyze.analyze(self.folder, set())

    def test_missing_area_exits_two_instead_of_silently_ignoring_the_filter(self):
        stderr = io.StringIO()
        with redirect_stderr(stderr), self.assertRaises(SystemExit) as exc:
            analyze.main([str(MAIN_RUN), "--domain", "writing", "--domain", "images"])
        self.assertEqual(exc.exception.code, 2)
        self.assertIn("missing areas", stderr.getvalue())

    def test_rescore_reads_full_hits_ignoring_saved_top_and_notices(self):
        base, skill = result("a", "baseline", 0), result("a", "skill", 0)
        save(self.folder, [base, skill])
        (self.folder / "writing").mkdir()
        (self.folder / base["file"]).write_text("I hope this helps! I hope this helps!", encoding="utf-8")
        (self.folder / skill["file"]).write_text("Our [customer name] team grew.", encoding="utf-8")
        archive = self.folder / "results.json"
        original = archive.read_bytes()
        [area] = analyze.analyze(self.folder, set(), True)["areas"]
        self.assertEqual(area["lower"], 1)
        [hit] = area["hits"]
        self.assertEqual(hit["rule"], "W004")
        self.assertEqual(hit["change"], -2)
        self.assertEqual(archive.read_bytes(), original)
        self.assertFalse((self.folder / "results.md").exists())

    def test_rescore_rejects_an_outside_filename(self):
        row = dict(result("a", "baseline", 0), file="../elsewhere.md")
        save(self.folder, [row])
        with self.assertRaisesRegex(ValueError, "inside the run folder"):
            analyze.analyze(self.folder, set(), True)

    def test_skill_only_runs_compare_same_area_and_runs(self):
        candidate = ROOT / "evals/results/2026-12-10-length-and-limits/writing-3/haiku"
        previous = ROOT / "evals/results/2026-12-09-haiku-opus/haiku"
        report = analyze.analyze(candidate, set(), previous=previous)
        [area] = report["areas"]
        self.assertEqual(report["before"], "previous skill")
        self.assertEqual(report["scores"], "current")
        self.assertEqual(area["pairs"], 18)
        self.assertGreater(area["size_after"], area["size_before"])
        with self.assertRaisesRegex(ValueError, "different prompts or runs"):
            analyze.analyze(candidate, set(), previous=ROOT / "evals/results/2026-12-07-sonnet")


if __name__ == "__main__":
    unittest.main()
