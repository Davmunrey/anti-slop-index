# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""The offline editor must ship the tested engine without loading remote content."""
import json
import re
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build_site  # noqa: E402
import review_page  # noqa: E402


def build():
    return review_page.build(build_site.BASE_CSS, build_site.MARK, build_site.CREDIT)


class ReviewPage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.page = build()

    def test_description_counts_languages_in_the_bundle(self):
        rules = {"writing": {}, "writing-ca": {}, "writing-any": {}, "code": {}}
        with patch.object(review_page.web_rules, "bundle", return_value=rules):
            page = build()
        self.assertIn('content="Check writing in 2 languages,', page)

    def test_examples_are_data_even_when_they_contain_html(self):
        value = {"sample": "</ScRiPt><script>void 0</script><!--"}
        with patch.object(review_page.web_rules, "bundle", return_value=value):
            page = build()
        self.assertEqual(page.lower().count("</script>"), 3)
        data = page.split('id="data" type="application/json">')[1].split('</script>')[0]
        self.assertNotIn("<", data)
        self.assertEqual(json.loads(data), value)

    def test_review_works_as_a_single_file(self):
        self.assertIn("connect-src 'none'", self.page)
        self.assertIn("default-src 'none'", self.page)
        self.assertNotRegex(self.page, r'<(?:script|img|iframe) [^>]*src=')
        self.assertIn(build_site.CREDIT, self.page)
        packed = self.page.split('id="worker" type="application/json">')[1].split('</script>')[0]
        self.assertTrue(json.loads(packed).startswith(review_page.read('score.js')))

    def test_the_editor_controls_exist_once(self):
        markup = self.page.split("<script>")[0]
        ids = re.findall(r' id="([^"]+)"', markup)
        self.assertEqual(len(ids), len(set(ids)))
        for key in re.findall(r"\$\('([^']+)'\)", review_page.read("editor.js")):
            self.assertIn(key, ids)

    def test_interface_stays_in_english(self):
        self.assertIn('<html lang="en">', self.page)
        self.assertNotIn("navigator.language", review_page.read("editor.js"))
        self.assertIn("Set baseline", self.page)
        self.assertIn("Copy rule link", self.page)
