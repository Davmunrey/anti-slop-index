# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Keep the offline editor's read-only examples in sync with the homepage."""
import json
import re
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build_site  # noqa: E402
import examples  # noqa: E402
import review_page  # noqa: E402


def editor():
    return review_page.build(build_site.BASE_CSS, build_site.MARK, build_site.CREDIT)


def samples(page):
    return json.loads(re.search(r"^const samples = (.+);$", page, re.MULTILINE)[1])


class EditorExamples(unittest.TestCase):
    def test_preview_keeps_the_entire_edit_and_its_explanation(self):
        data = samples(editor())
        self.assertEqual(set(data), {"writing", "code", "chat-style"})
        for area, (_, draft, revision, note) in examples.EXAMPLES.items():
            with self.subTest(area=area):
                self.assertEqual(data[area]["draft"], draft)
                self.assertEqual(data[area]["revision"], revision)
                self.assertEqual(data[area]["note"], note)
                self.assertIn(revision, draft)
                self.assertNotEqual(draft, revision)

    def test_comparison_uses_the_scorer_for_both_versions(self):
        for area, sample in samples(editor()).items():
            with self.subTest(area=area):
                before = build_site.slop_score.score_text(sample["draft"], area)
                after = build_site.slop_score.score_text(sample["revision"], area)
                self.assertEqual(sample["comparison"],
                                 f'{before["size"]} → {after["size"]} {after["unit"]} · '
                                 f'Score {before["score"]:.1f} → {after["score"]:.1f}')
                self.assertLess(after["score"], before["score"])

    def test_revision_and_note_cannot_close_the_script(self):
        raw = "</script><script>unexpected()</script>"
        row = ("Writing", "Example " + raw, raw, raw)
        with patch.object(review_page, "EXAMPLES", {"writing": row}):
            page = editor()
        self.assertEqual(page.lower().count("</script>"), 3)
        self.assertNotIn(raw, page)
        self.assertEqual(samples(page)["writing"]["revision"], raw)
        self.assertEqual(samples(page)["writing"]["note"], raw)

    def test_preview_starts_closed_and_outside_the_draft(self):
        page = editor().split('<script id="data"', 1)[0]
        self.assertRegex(page, r'<button id="previewEdit"[^>]+aria-expanded="false" '
                               r'aria-controls="revision" hidden>')
        self.assertRegex(page, r'<section id="revision"[^>]+hidden>')
        self.assertEqual(page.count("<textarea"), 1)
        self.assertLess(page.index("</textarea>"), page.index('id="revision"'))
