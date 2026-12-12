# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Verify the copy and download source and the readable page with scripting off."""
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import skill_picker  # noqa: E402


def sources(page):
    match = re.search(r'<script type="application/json" id="sp-files">(.*?)</script>', page, re.S)
    return json.loads(match[1])


class SkillPickerTests(unittest.TestCase):
    def test_every_download_has_the_original_skill_with_credit_and_metadata(self):
        files = sources(skill_picker.build())
        paths = list(skill_picker.SKILLS_DIR.glob("*/SKILL.md"))
        self.assertEqual(len(files), len(paths))
        for path in paths:
            slug = path.parent.name.removeprefix("anti-slop-")
            text = files["skill-" + slug]
            self.assertEqual(text.encode("utf-8"), path.read_bytes())
            self.assertIn("CC BY 4.0", text.split("\n---\n", 1)[1])

    def test_each_choice_has_a_readable_no_script_target_and_sources(self):
        page = skill_picker.build()
        for key, raw in sources(page).items():
            self.assertIn(f'href="#{key}"', page)
            self.assertIn(f'<option value="{key}">', page)
            article = page.split(f'<article id="{key}"', 1)[1].split('</article>', 1)[0]
            self.assertNotIn("hidden", article.split(">", 1)[0])
            self.assertIn('/SOURCES.md"', article)
            self.assertIn('/SKILL.md"', article)
            self.assertIn("Keep this line in copies and adaptations.", article)
            words = len(raw.split("\n---\n", 1)[1].split())
            self.assertIn(f"{words} words", article)
            self.assertNotIn("<h1>", article)
            self.assertIn("<h3>", article)

    def test_markup_inside_the_skill_cannot_close_a_script_or_add_an_element(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(skill_picker, "SKILLS_DIR", Path(tmp)):
            directory = Path(tmp) / "anti-slop-writing"
            directory.mkdir()
            path = directory / "SKILL.md"
            body = "# Test\n\n</script><img src=x>\n\n4. Finish the edit.\n"
            path.write_text("---\nname: test\n---\n" + body, encoding="utf-8")
            page = skill_picker.build()
            self.assertNotIn("<img", page)
            self.assertIn("&lt;img", page)
            self.assertIn('<ol start="4">', page)
            self.assertEqual(sources(page)["skill-writing"], path.read_text(encoding="utf-8"))

    def test_missing_front_matter_cannot_make_copy_drop_the_first_paragraph(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(skill_picker, "SKILLS_DIR", Path(tmp)):
            directory = Path(tmp) / "anti-slop-writing"
            directory.mkdir()
            (directory / "SKILL.md").write_text("# Title\n\n---\nCredit\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                skill_picker.build()
