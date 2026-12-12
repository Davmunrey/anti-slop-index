# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Scorer behavior at the boundaries between input formats and reports."""
import io
import json
import re
import runpy
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from scorer import slop_score


class ScorerEdges(unittest.TestCase):
    def cli(self, *args, expected=0, text=""):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err), patch("sys.stdin", io.StringIO(text)):
            try:
                status = slop_score.main(list(args))
            except SystemExit as exc:
                status = exc.code
        self.assertEqual(status, expected, err.getvalue())
        return out.getvalue(), err.getvalue()

    def test_slide_checks_survive_language_and_format_detection(self):
        # Belarusian prose without the letter ў can resemble Ukrainian.
        prose = ("На стале ляжалі кнігі і аловак. Дзеці чыталі казкі пра лес і пра птушак. "
                 "Потым яны пайшлі дадому праз парк і сустрэлі там маці з маленькім сынам.")
        text = "---\nmarp: true\n---\n" + prose
        self.assertEqual(slop_score.detect_domains(Path("talk.md"), text), ["writing-any", "slides"])
        html = '<div class="slide">Opening</div>'
        self.assertEqual(slop_score.detect_domains(Path("talk.html"), html), ["design", "slides"])

    def test_match_ending_in_a_newline_does_not_touch_the_next_line(self):
        text = "one\ntwo\nthree\nfour"
        hit = re.search("two\nthree\n", text)
        self.assertTrue(slop_score.touches(text, hit, {2}))
        self.assertTrue(slop_score.touches(text, hit, {3}))
        self.assertFalse(slop_score.touches(text, hit, {1, 4}))

    def test_zero_top_hides_scored_findings_but_keeps_notices_and_gate(self):
        out, err = self.cli("-", "--top", "0", "--max-score", "0", expected=1,
                            text="Dear [Recipient Name],\nI hope this helps.")
        self.assertFalse(err)
        self.assertIn("use --top", out)
        self.assertNotIn("W004", out)
        self.assertIn("W022", out)

    def test_sarif_shares_rule_metadata_and_keeps_each_file_location(self):
        with tempfile.TemporaryDirectory() as folder:
            for i in [1, 2]:
                Path(folder, f"draft{i}.md").write_text("\n" * i + "I hope this helps.", encoding="utf-8")
            out, _ = self.cli(folder, "--sarif")
        run, = json.loads(out)["runs"]
        self.assertEqual([rule["id"] for rule in run["tool"]["driver"]["rules"]], ["W004"])
        locations = [row["locations"][0]["physicalLocation"] for row in run["results"]]
        self.assertEqual([(loc["artifactLocation"]["uri"].split("/")[-1], loc["region"]["startLine"])
                          for loc in locations], [("draft1.md", 2), ("draft2.md", 3)])

    def test_plain_rule_listing_includes_every_id_in_the_json_catalogue(self):
        script = Path(slop_score.__file__)
        listing = io.StringIO()
        with patch.object(sys, "path", [str(script.parent), *sys.path]), redirect_stdout(listing), \
                patch.object(sys, "argv", [str(script), "--list-rules"]), self.assertRaises(SystemExit) as result:
            runpy.run_path(str(script), run_name="__main__")
        self.assertEqual(result.exception.code, 0)
        data, _ = self.cli("--list-rules", "--json")
        self.assertCountEqual([line.split()[0] for line in listing.getvalue().splitlines()],
                              [rule["id"] for rule in json.loads(data)])

    def test_missing_path_is_an_error_but_an_empty_directory_is_valid(self):
        out, err = self.cli(expected=2)
        self.assertFalse(out)
        self.assertIn("give at least one path", err)
        with tempfile.TemporaryDirectory() as folder:
            out, err = self.cli(folder)
        self.assertFalse(out.strip())
        self.assertIn("no supported files found", err)

    def test_changed_since_explains_when_git_is_unavailable(self):
        with patch("subprocess.run", side_effect=FileNotFoundError):
            out, err = self.cli(".", "--changed-since", "main", expected=2)
        self.assertFalse(out)
        self.assertIn("git is not installed", err)

    def test_unrelated_histories_are_distinct_from_a_shallow_clone(self):
        with tempfile.TemporaryDirectory() as folder:
            for args in (["init"], ["commit", "--allow-empty", "-m", "one"], ["branch", "base"],
                         ["checkout", "--orphan", "new-root"], ["commit", "--allow-empty", "-m", "two"]):
                subprocess.run(["git", "-c", "user.name=ci", "-c", "user.email=ci@example.invalid", *args],
                               cwd=folder, capture_output=True, check=True)
            out, err = self.cli(folder, "--changed-since", "base", expected=2)
        self.assertFalse(out)
        self.assertIn("base and HEAD share no commit", err)
        self.assertNotIn("shallow", err)
