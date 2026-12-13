# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Check recommendations independently of the collection and refresh pipeline."""
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build_index  # noqa: E402
import build_site  # noqa: E402
import common  # noqa: E402
import project_listing  # noqa: E402
import trends_page  # noqa: E402


class PublicIndex(unittest.TestCase):
    def test_require_a_repository_and_known_whole_star_count(self):
        for count in (None, "500", 500.5, True, 0, 499, 500, 501):
            with self.subTest(count=count):
                entry = dict(repo="example/project", stats=dict(stars=count))
                self.assertEqual(project_listing.listed_project(entry), count in (500, 501))
                self.assertFalse(project_listing.web_reference(entry))
        self.assertFalse(project_listing.listed_project({"repo": "example/project"}))
        for url in ("https://github.com/x/y", "https://www.GitHub.com./x/y", "javascript://example.org"):
            self.assertFalse(project_listing.web_reference(dict(url=url)))

    def test_crossing_the_threshold_changes_all_views_but_keeps_all_sources(self):
        config = common.load_config()
        sample = dict(domain="code", kind="skill", tier="core", summary="Compare two examples.",
                      evidence="tests", license="MIT", verdict="Read the tests.", added="2026-12-10")
        entries = [dict(sample, repo="a/below", stats={"stars": 499}, added="2026-12-11"),
                   dict(sample, repo="b/unknown"), dict(sample, repo="c/edge", stats={"stars": 500}),
                   dict(sample, title="Field guide", url="https://example.org/", slug="guide")]
        with tempfile.TemporaryDirectory() as folder, patch.object(common, "INDEX_DIR", Path(folder)):
            common.write_entry(Path(folder) / "domains.json", config)
            for entry in entries:
                common.write_entry(Path(folder) / "code" / common.entry_filename(entry), entry)
            area = next(d for d in config["domains"] if d["id"] == "code")
            source = build_index.render_area(area, entries)
            directory = build_site.directory()
            for page in (build_index.render(), build_index.render_overview(), source, directory,
                         build_site.feed(entries).decode(), trends_page.build()):
                self.assertIn("c/edge", page)
                self.assertNotIn("a/below", page)
                self.assertNotIn("b/unknown", page)
            self.assertIn('data-date="2026-12-10" data-count="1"', directory)
            self.assertIn("Field guide", directory.split("Web references", 1)[1])
            references = source.split("## Web references", 1)[1]
            self.assertIn("Field guide", references)
            self.assertNotIn("stars", references)
            self.assertNotIn("Field guide", build_site.feed(entries).decode())
            self.assertEqual(len(common.load_entries()), 4)
            self.assertEqual(build_site.index_html()[1]["entries"], 1)
            entries[0]["stats"]["stars"] = 501
            common.write_entry(Path(folder) / "code/a--below.json", entries[0])
            self.assertEqual(build_site.index_html()[1]["entries"], 2)
            self.assertIn("a/below", build_index.render())

    def test_a_web_reference_alone_is_never_an_empty_project_suggestion(self):
        domain = dict(id="writing", title="Writing", blurb="Guides.")
        entry = dict(domain="writing", url="https://example.org/", title="Editor notes", kind="field-guide",
                     evidence="none", license="MIT", summary="Notes on prose.", verdict="Read the examples.")
        self.assertIn("## Web references", build_index.render_area(domain, [entry]))
        self.assertNotIn("Editor notes", " ".join(build_index.best_known([entry], common.load_config())))
        self.assertEqual(build_index.stars_text(entry), "n/a")
        self.assertNotIn(b"<item>", build_site.feed([entry]))
        with patch.object(build_site, "load_entries", return_value=[(None, entry)]):
            sections, facts = build_site.index_html()
        self.assertFalse(sections)
        self.assertEqual(facts["entries"], 0)
        self.assertIn("Editor notes", facts["references"])

    def test_trends_embed_only_listed_projects_and_keep_their_full_history(self):
        data = trends_page.build().split('id="data">', 1)[1].split('</script>', 1)[0]
        payload = json.loads(data)
        catalog = {e["repo"] for _, e in common.load_entries() if project_listing.listed_project(e)}
        self.assertEqual(payload["minimum"], 500)
        self.assertEqual(set(payload["catalog"]), catalog)
        history = json.loads((ROOT / "research/star-history/bootstrap.json").read_text())
        for day, counts in history.items():
            self.assertEqual(payload["history"][day], {k: v for k, v in counts.items() if k in catalog})

    def test_hand_written_library_choices_are_still_eligible(self):
        page = (ROOT / "index/LIBRARIES.md").read_text(encoding="utf-8")
        choices = re.findall(r"\]\(https://github.com/([^/]+/[^/)]+)\)", page)
        self.assertTrue(choices)
        eligible = {e["repo"] for _, e in common.load_entries() if project_listing.listed_project(e)}
        self.assertEqual(set(choices) - eligible, set())
