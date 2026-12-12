# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Every pause in the proof leaves a complete sentence or a runnable loop."""
import ast
import html
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import build_site  # noqa: E402
import examples  # noqa: E402


def plain(markup):
    return html.unescape(re.sub(r"<[^>]*>", "", markup))


class EditingTests(unittest.TestCase):
    def test_each_cut_in_the_rendered_page(self):
        # Read the actual <del> boundaries, including spaces and line endings.
        # These are reviewed intermediate texts, independent of the builder.
        expected = {
            "writing": [
                "Search now takes 80 ms, down from 420 ms. It's worth noting that faster searches save users time.",
                "Search now takes 80 ms, down from 420 ms.",
            ],
            "code": ["for row in rows:\n    print(row.name)"],
            "chat-style": [
                "I'd be happy to help.\n\nRun git status to see which files have changed.\n\nI hope this helps!",
                "Run git status to see which files have changed.\n\nI hope this helps!",
                "Run git status to see which files have changed.",
            ],
        }
        page = build_site.build()
        self.assertEqual(expected.keys(), examples.EXAMPLES.keys())
        for domain, steps in expected.items():
            with self.subTest(domain=domain):
                section = page.split(f'id="proof-{domain}"', 1)[1].split('</article>', 1)[0]
                draft = section.split('<p class="sample-text">')[1].split('</p>')[0]
                result = section.split('<p class="result">')[1].split('</p>')[0]
                self.assertEqual(plain(draft), examples.EXAMPLES[domain][1])
                for step in steps:
                    draft, count = re.subn(r"<del\b[^>]*>.*?</del>", "", draft, count=1, flags=re.S)
                    self.assertEqual(count, 1)
                    self.assertEqual(plain(draft), step)
                self.assertNotIn("<del", draft)
                self.assertEqual(plain(result), steps[-1])
                self.assertEqual(plain(result), examples.EXAMPLES[domain][2])

    def test_removing_the_comment_preserves_the_program(self):
        _, draft, edit, _ = examples.EXAMPLES["code"]
        self.assertEqual(ast.dump(ast.parse(draft)), ast.dump(ast.parse(edit)))

    def test_scoring_changes_cannot_silently_change_the_demonstration(self):
        for matches in ([], [(1, 4, "W006")], [(23, 28, "C001")],
                        [(2, 14, "C001"), (24, 28, "C002")]):
            with self.subTest(matches=matches), self.assertRaises(ValueError):
                examples.marked_draft("code", matches, build_site.DELE)
