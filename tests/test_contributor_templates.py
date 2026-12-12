# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Copy the example as a contributor would and run the real skill checks."""
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import validate  # noqa: E402


class ContributorTemplates(unittest.TestCase):
    def test_renamed_examples_pass_skill_checks_and_keep_the_credit(self):
        examples = ROOT / ".github" / "examples"
        with TemporaryDirectory() as tmp:
            folder = Path(tmp) / "skills" / "anti-slop-sample"
            folder.mkdir(parents=True)
            for filename in ("SKILL.md", "SOURCES.md"):
                text = (examples / (filename + ".template")).read_text(encoding="utf-8")
                self.assertIn("anti-slop-example", text)
                (folder / filename).write_text(text.replace("anti-slop-example", folder.name), encoding="utf-8")
            with patch.multiple(validate, ROOT=Path(tmp), SKILLS_DIR=folder.parent, errors=[]):
                validate.check_skills()
                self.assertEqual(validate.errors, [])
            original = validate.SKILLS_DIR / "anti-slop-writing" / "SKILL.md"
            credit = original.read_text(encoding="utf-8").splitlines()[-1]
            self.assertEqual((folder / "SKILL.md").read_text(encoding="utf-8").splitlines()[-1], credit)
