# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Check directory controls, bookmarks and the working examples on the homepage."""
import json
import sys
import unittest
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import build_site  # noqa: E402
from common import entry_url, load_entries  # noqa: E402


class Directory(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.entries = {}
        self.options = {}
        self.anchors = []
        self.ids = []
        self.select = None
        self.feed(source)
        self.close()

    def handle_starttag(self, tag, attrs):
        data = dict(attrs)
        if "id" in data:
            self.ids.append(data["id"])
        if data.get("id") == "recent":
            self.latest = data
        if tag == "select":
            self.select = data["id"]
            self.options[self.select] = []
        if tag == "option" and data["value"]:
            self.options[self.select].append(data["value"])
        if tag == "li" and "data-area" in data:
            self.current = data
        if tag == "a":
            href = data["href"]
            self.anchors.append(href)
            if data.get("class") == "name":
                self.entries[href] = self.current


class DirectoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entries = [e for _, e in load_entries() if e.get("repo") and
                       (e.get("stats") or {}).get("stars", 0) >= 500]
        cls.page = Directory(build_site.directory())

    def test_bookmark_keys_are_unique_and_independent_of_sort_order(self):
        self.assertCountEqual(self.page.entries, [entry_url(e) for e in self.entries])
        for entry in self.entries:
            html = build_site.entry_item(entry, 314, "Test area")
            self.assertIn(entry_url(entry), Directory(html).entries)

    def test_every_entry_keeps_the_exact_filter_values(self):
        for entry in self.entries:
            attrs = self.page.entries[entry_url(entry)]
            self.assertNotIn("hidden", attrs)  # usable without JavaScript
            self.assertEqual(attrs["data-area"], entry["domain"])
            for key in ("kind", "license", "tier", "evidence", "added"):
                self.assertEqual(attrs[f"data-{key}"], entry[key])
            self.assertEqual(attrs["data-languages"].split(), entry.get("languages", ["en"]))

    def test_latest_collection_covers_the_last_day_of_additions(self):
        dates = [entry["added"] for entry in self.entries]
        self.assertEqual(self.page.latest["data-date"], max(dates))
        self.assertEqual(int(self.page.latest["data-count"]), dates.count(max(dates)))

    def test_filter_menus_include_all_languages_and_license_variants(self):
        languages = {code for entry in self.entries for code in entry.get("languages", ["en"])}
        self.assertCountEqual(self.page.options["language"], languages)
        for control, key in [("area", "domain"), ("kind", "kind"), ("license-filter", "license"),
                             ("evidence", "evidence"), ("tier", "tier")]:
            self.assertCountEqual(self.page.options[control], {entry[key] for entry in self.entries})

    def test_navigation_has_unique_targets(self):
        ids = self.page.ids
        self.assertEqual(len(ids), len(set(ids)))
        for href in self.page.anchors:
            if href.startswith("#"):
                self.assertIn(href[1:], ids)
        for area in self.page.options["area"]:
            self.assertIn("nav-area-" + area, ids)
            self.assertIn("#area-" + area, self.page.anchors)
        self.assertIn("../review/", self.page.anchors)

    def test_metadata_cannot_insert_elements_or_attributes(self):
        license_name = 'mixed " onclick="alert(1) & <script>'
        entry = dict(self.entries[0], license=license_name, title="<img src=x>")
        markup = build_site.entry_item(entry, 0, "Test")
        self.assertNotIn("<img", markup)
        self.assertNotIn("<script>", markup)
        data = Directory(markup).entries[entry_url(entry)]
        self.assertEqual(data["data-license"], license_name)
        self.assertNotIn("onclick", data)
        menu = '<select id="test">' + build_site.options([license_name], {}) + '</select>'
        self.assertEqual(Directory(menu).options["test"], [license_name])

    def test_only_web_links_can_be_bookmarked_or_exported(self):
        for url in ("javascript:alert(1)", "//example.org", "data:text/html,test", "https:/missing-host"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                build_site.entry_item(dict(self.entries[0], url=url), 0, "Test")


class ProofTests(unittest.TestCase):
    def test_checkout_links_and_totals(self):
        from examples import SHIPPING, checkout
        markup = checkout()
        home = Directory(build_site.build())
        self.assertIn(f"{build_site.REPO_URL}/tree/main/examples/pr-review", home.anchors)
        self.assertIn(f"{build_site.REPO_URL}/tree/main/examples/project-guides", home.anchors)
        compare = f"{build_site.REPO_URL}/tree/main/examples/pr-review/#compare-by-pr-number-in-github-actions"
        self.assertIn(compare, home.anchors)
        self.assertIn(f"{build_site.REPO_URL}/blob/main/examples/pr-review/models.md", home.anchors)
        self.assertIn(f"{build_site.REPO_URL}/tree/main/examples/pr-review/#check-free-shipping", home.anchors)
        line = next(i for i, text in enumerate((ROOT / SHIPPING).read_text().splitlines(), 1)
                    if "totalCents >= thresholdCents" in text)
        self.assertIn(f"{build_site.REPO_URL}/blob/main/{SHIPPING}#L{line}", home.anchors)
        self.assertEqual(len(home.ids), len(set(home.ids)))
        self.assertEqual(markup.count("LOGIC001"), 1)
        self.assertEqual(markup.count('type="radio"'), 3)
        self.assertIn('value="5000" checked', markup)
        for price in ("€49.99", "€50.00", "€50.01"):
            self.assertIn(price, markup)

    def test_shipping_fixture_and_contract_must_verify_before_publication(self):
        from examples import SHIPPING, _shipping_check
        from scorer import business
        source = (ROOT / SHIPPING).read_bytes()
        manifest = json.loads((ROOT / business.MANIFEST).read_bytes())
        cases = [item for item in manifest["cases"] if item["file"] == SHIPPING]
        cases.sort(key=lambda c: c["args"], reverse=True)

        def verify(data):
            return _shipping_check(json.dumps({"version": 1, "cases": cases}).encode(), data)

        ordered, finding = verify(b"// Moved\n" + source)
        self.assertEqual([item["args"][0] for _, item in ordered], [4999, 5000, 5001])
        self.assertEqual(finding["case"], 2)
        self.assertIn(b"totalCents >=", source.splitlines()[finding["line"] - 2])
        with self.assertRaises(ValueError):
            verify(source.replace(b">=", b">"))
        with self.assertRaises(ValueError):
            verify(source + b"\nsideEffect()")
        cases[1]["expected"] = False
        with self.assertRaises(ValueError):
            verify(source)
        cases.pop(1)
        with self.assertRaises(ValueError):
            verify(source)

    def test_examples_link_to_the_rules_that_matched(self):
        from examples import EXAMPLES, build
        scorer = build_site.slop_score
        proof = build(scorer, build_site.DELE)
        for domain, (_, draft, edit, _) in EXAMPLES.items():
            section = proof.split(f'id="proof-{domain}"', 1)[1].split('</article>', 1)[0]
            before = scorer.score_text(draft, domain)
            after = scorer.score_text(edit, domain)
            with self.subTest(domain=domain):
                self.assertGreater(before["score"], after["score"])
                self.assertEqual(section.count('<del '), sum(f["hits"] for f in before["findings"]))
                for row in before["findings"]:
                    self.assertIn(f'href="review/#{row["id"]}"', section)
                self.assertIn(f'href="review/#demo-{domain}"', section)
                for result in (before, after):
                    self.assertIn(f'{result["size"]} {result["unit"]}', section)

    def test_home_defers_the_catalogue_skills_and_editor(self):
        page = build_site.build()
        home = Directory(page)
        self.assertIn('<code>npx skills add Davmunrey/anti-slop-index</code>', page)
        self.assertIn("review/#blank", home.anchors)
        self.assertIn("directory/", home.anchors)
        self.assertIn("skills/", home.anchors)
        self.assertFalse(home.entries)
        self.assertNotIn("sp-files", home.ids)
        self.assertNotIn("worker", home.ids)
        self.assertNotRegex(page, r"<iframe[^>]+src=")
        self.assertEqual(page.count('aria-pressed="true"'), 1)

    def test_example_links_reach_the_skill_and_editor(self):
        from examples import EXAMPLES
        home = Directory(build_site.build())
        picker = Directory(build_site.skills())
        for domain in EXAMPLES:
            with self.subTest(domain=domain):
                self.assertIn(f"skills/#skill-{domain}", home.anchors)
                self.assertIn(f"skill-{domain}", picker.ids)
                self.assertIn(f"review/#demo-{domain}", home.anchors)
