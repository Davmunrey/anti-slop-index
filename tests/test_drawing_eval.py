# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Verify the frozen briefs, SVG inventory and decisions for issue 66."""
import io
import runpy
import unittest
from contextlib import redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parents[1] / "evals/results/2026-12-13-specific-drawings"
TALLY = runpy.run_path(str(HERE / "tally.py"))


class DrawingEval(unittest.TestCase):
    def test_prompts_and_dimensions(self):
        old = TALLY["read"]("../2026-12-10-drawing-film-review/prompts.json")
        current = TALLY["read"]("prompts.json")
        sizes = {"jazz-poster": ("600", "850"), "llm-header": ("1200", "630")}
        self.assertEqual(current["system"], old["system"])
        self.assertEqual(current["tasks"], [t for t in old["tasks"] if t["id"] in sizes])
        for path in (HERE / "replies").glob("*.svg"):
            with self.subTest(path=path):
                tag = path.read_text(encoding="utf-8").split(">", 1)[0]
                self.assertTrue(tag.startswith("<svg "))
                width, height = sizes[path.name.split(".")[0]]
                self.assertIn(f' width="{width}"', tag)
                self.assertIn(f' height="{height}"', tag)

    def test_published_results(self):
        with redirect_stdout(io.StringIO()) as output:
            runpy.run_path(str(HERE / "tally.py"), run_name="__main__")
        table, first, second = output.getvalue().strip().rsplit("\n", 2)
        self.assertEqual(first, "First revision accepted True")
        self.assertEqual(second, "Poster revision accepted True")
        self.assertIn(table, (HERE / "README.md").read_text(encoding="utf-8"))

    def test_incomplete_or_overlapping_replies_fail(self):
        grades = TALLY["read"]("grades.json")
        arms = TALLY["read"]("arms.json")
        for extra in ({}, grades):
            with self.assertRaises(ValueError):
                TALLY["report"](grades, arms, extra)

    def test_grade_needs_evidence_and_boolean_answers(self):
        for row in ({"P": True}, {"P": "no", "evidence": "cue"}, {"P": True, "evidence": " "}):
            with self.assertRaises(ValueError):
                TALLY["counts"]([row] * 3, "P")
        with self.assertRaises(ValueError):
            TALLY["counts"]([], "P")

    def test_decisions_reject_ties_losses_and_incomplete_controls(self):
        header = {"L+C": 1, "R": 3, "F": 3}
        poster = {"P": 0, "R": 3, "F": 3, "T": 3}
        better = dict(poster, P=2)
        decide = TALLY["decisions"]
        self.assertEqual(decide([header, header], [poster, poster], better), (False, True))
        self.assertEqual(decide([header, header], [poster, better], dict(poster, P=1)), (True, False))
        for key in ("L+C", "R", "F"):
            worse = {**header, key: 0}
            self.assertFalse(decide([header, worse], [poster, better], better)[0])
        for key in "RFT":
            worse = {**better, key: 2}
            self.assertEqual(decide([header, header], [poster, worse], worse), (False, False))
