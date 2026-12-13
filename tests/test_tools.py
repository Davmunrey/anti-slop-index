# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Checks on the files that let others run the scorer: the action, the pre-commit hook and the package.
CI runs the action and installs the package; these tests catch a broken path before that."""
import os
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class Tools(unittest.TestCase):
    def test_the_hook_entry_is_an_executable_script(self):
        text = (ROOT / ".pre-commit-hooks.yaml").read_text()
        entry = re.search(r"^\s*entry:\s*(\S+)", text, re.M).group(1)
        self.assertIn("language: script", text)
        self.assertTrue((ROOT / entry).is_file(), entry)
        self.assertTrue(os.access(ROOT / entry, os.X_OK), f"{entry} needs the executable bit")
        self.assertTrue((ROOT / entry).read_text().startswith("#!/usr/bin/env python3"))

    def test_the_action_runs_the_scorer_it_ships_with(self):
        text = (ROOT / "action.yml").read_text()
        self.assertIn("using: composite", text)
        self.assertIn('"$GITHUB_ACTION_PATH/scorer/slop_score.py"', text)
        # Inputs must not be pasted into the script, where a crafted value would run as code.
        run = text.split("run: |", 1)[1]
        self.assertNotIn("${{", run)

    def test_the_package_points_at_the_scorer_and_its_rules(self):
        text = (ROOT / "pyproject.toml").read_text()
        self.assertIn('package-dir = { anti_slop = "scorer" }', text)
        self.assertIn('anti_slop = ["rules/*.json", "website.md", "coding.md", "console/*"]', text)
        self.assertIn('slop-score = "anti_slop.slop_score:main"', text)
        self.assertIn('slop-web = "anti_slop.web:main"', text)
        self.assertIn('slop-code = "anti_slop.web:code_main"', text)
        self.assertTrue((ROOT / "scorer" / "__init__.py").is_file())
        self.assertIn('slop-console = "anti_slop.console:main"', text)
        self.assertIn("def main(", (ROOT / "scorer" / "slop_score.py").read_text())
        self.assertIn("dependencies = []", text)


if __name__ == "__main__":
    unittest.main()
