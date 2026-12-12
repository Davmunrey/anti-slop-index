# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Directory search markup. Run this file directly to also test the browser logic with Node 18+."""
import html
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build_site  # noqa: E402


class DirectorySearch(unittest.TestCase):
    def test_search_covers_name_notes_language_and_metadata_without_changing_the_link(self):
        entry = dict(repo="sample/my-guide", domain="writing", kind="field-guide",
                     languages=["es"], summary="Clichés & stock phrases", verdict="Good examples.",
                     make_it_yours="Add your terminology.", tier="core", evidence="tests",
                     license="MIT", added="2026-12-12")
        markup = build_site.entry_item(entry, 0, "Writing")
        text = html.unescape(re.search(r'data-text="([^"]*)"', markup)[1])
        for term in ("sample/my-guide", "clichés & stock phrases", "good examples", "terminology",
                     "spanish", "writing", "mit", "tests", "field-guide"):
            self.assertIn(term, text)
        self.assertIn('href="https://github.com/sample/my-guide"', markup)
        self.assertIn("Clichés &amp; stock phrases", markup)

    def test_empty_state_is_hidden_until_needed_and_describes_the_recovery_action(self):
        page = build_site.directory()
        self.assertIn(build_site.SEARCH_JS, page)
        empty = re.search(r'<div id="empty"[^>]*hidden>(.*?)</div>', page, re.S)[1]
        button = re.search(r'<button [^>]*id="recover"[^>]*>', empty)[0]
        self.assertIn('type="button"', button)
        for label in re.search(r'aria-describedby="([^"]+)"', button)[1].split():
            self.assertIn(f'id="{label}"', empty)


def check_javascript():
    """Exercise the same pure functions that ship in directory/index.html, without a DOM package."""
    checks = r"""
const assert = require('node:assert/strict');
const hit = (query, text) => matches(searchText(text), keywords(query));
const ui = 'demo/Example UI-library, MIT, tests. A café dashboard.';
assert(hit('Show me UI libraries with tests', ui));
assert(hit('tests, MIT + dashboard', ui));
assert(hit('dashboard café', ui));
assert(hit('CAFE\u0301, demo', ui));
assert(hit('example/cafe', ui));
assert(!hit('dashboard Python', ui));
assert(hit('writing skills', 'skill for writing'));
assert(hit('日本語', '日本語の文章'));
assert(!hit('C++', 'plain C'));
assert(!hit('me', 'sample'));
assert(hit('', 'anything'));
assert.equal(recovery(1, 23, false).label, 'Show 1 match');
assert.equal(recovery(9, 0, true).keep, 'query');
assert.equal(recovery(0, 3, false).keep, 'filters');
assert.equal(recovery(0, 0, false).keep, '');
assert.equal(recovery(0, 0, true).title, 'No bookmarks yet');
"""
    subprocess.run(["node", "-e", build_site.SEARCH_JS + checks], check=True)


if __name__ == "__main__":
    check_javascript()
    unittest.main()
