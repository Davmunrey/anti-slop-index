# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Follow published links offline, with the same project prefix as GitHub Pages."""
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import unittest
from urllib.parse import unquote, urljoin, urlsplit

DOCS = Path(__file__).resolve().parent.parent / "docs"
BASE = "https://davmunrey.github.io/anti-slop-index/"
ORIGIN = urlsplit(BASE)
ROUTES = ("", "directory/", "skills/", "review/", "compare/", "bench/", "console/", "trends/", "reports/", "setup/")


class Page(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.ids = set()
        self.links = []
        self.scripts = {}
        self.script = None
        self.text_tag = None
        self.feed(source)
        self.close()

    def handle_starttag(self, tag, attrs):
        if self.text_tag:
            return
        data = dict(attrs)
        if "id" in data:
            self.ids.add(data["id"])
        if tag in ("textarea", "title"):
            # In older HTMLParser versions these text fields can emit fake tags.
            self.text_tag = tag
        if tag == "script":
            self.script = data.get("id", "")
        if tag in ("a", "area", "link"):
            href = data.get("href")
            if not (tag == "link" and data.get("rel") == "icon" and href == "data:,"):
                self.links.append(href)
        if "src" in data:
            self.links.append(data["src"])
        if tag == "meta" and data.get("property") in ("og:image", "og:url"):
            self.links.append(data.get("content"))

    def handle_data(self, data):
        if self.script is not None:
            self.scripts[self.script] = self.scripts.get(self.script, "") + data

    def handle_endtag(self, tag):
        if tag == self.text_tag:
            self.text_tag = None
        if tag == "script":
            self.script = None


class SiteLinkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pages = {route: Page((DOCS / route / "index.html").read_text(encoding="utf-8"))
                     for route in ROUTES}
        cls.skills = json.loads(cls.pages["skills/"].scripts["sp-files"])
        scripts = cls.pages["review/"].scripts
        bundle = json.loads(scripts["data"])
        cls.rules = {rule["id"]: rule for domain in bundle.values() for rule in domain["rules"]}
        start = re.search(r"\bconst\s+samples\s*=\s*", scripts[""]).end()
        samples, _ = json.JSONDecoder().raw_decode(scripts[""][start:])
        cls.demos = {"demo-" + area for area, sample in samples.items() if sample and area in bundle}

    def check_link(self, route, href):
        self.assertTrue(href)
        self.assertNotRegex(href, r"[\s\\\x00-\x1f]|%(?![0-9a-fA-F]{2})")
        self.assertFalse(href.startswith("//") or href.endswith("#"))
        raw = urlsplit(href)
        self.assertNotIn("//", raw.path)
        self.assertNotRegex(raw.path, r"(?i)%(?:2f|5c)")
        if raw.scheme:
            self.assertEqual(raw.scheme, "https")
            self.assertTrue(raw.hostname)
            self.assertIsNone(raw.username)
            try:
                _ = raw.port  # urllib validates the port only when accessed.
            except ValueError as error:
                self.fail(str(error))
            if raw.hostname != ORIGIN.hostname:
                return  # External destinations are never requested.
        url = urlsplit(urljoin(BASE + route, href))
        self.assertEqual(url.netloc, ORIGIN.netloc)
        path = unquote(url.path)
        self.assertTrue(path.startswith(ORIGIN.path), path)
        target = path.removeprefix(ORIGIN.path)
        self.assertNotRegex(target, r"^/|\\|[\x00-\x1f]")
        self.assertFalse(set(target.split("/")) & {".", ".."})
        if target == "index.html" or target.endswith("/index.html"):
            target = target.removesuffix("index.html")
        if target not in self.pages:
            self.assertTrue((DOCS / target).is_file(), target)
            self.assertFalse(url.fragment)
            return
        fragment = url.fragment
        if not fragment:
            return
        if target == "console/" and fragment == "shipping":
            self.assertIn("#shipping", self.pages[target].scripts[""])
            self.assertTrue(json.loads(self.pages[target].scripts["shipping-replay"])["report"])
            return
        if target == "review/":
            if fragment == "blank":
                self.assertIn("#blank", self.pages[target].scripts[""])
                return
            if fragment in self.demos:
                return
            if fragment.upper() in self.rules:
                self.assertTrue(self.rules[fragment.upper()]["should_match"][0])
                return
        if target == "directory/":
            fragment = fragment.partition("?")[0]
        if target == "skills/" and fragment.startswith("skill-"):
            self.assertTrue(self.skills.get(fragment))
        self.assertIn(unquote(fragment), self.pages[target].ids)

    def test_published_links(self):
        for route, page in self.pages.items():
            for href in page.links:
                with self.subTest(page=route, href=href):
                    self.check_link(route, href)

    def test_legacy_bookmarks(self):
        # The landing script uses two simple ASCII regexes and a fixed scorer route.
        # Read the actual destination strings so a stale redirect cannot pass.
        script = self.pages[""].scripts[""]
        redirects = re.findall(
            r"""if\s*\(\s*/([^/]+)/\.test\(hash\)\s*\)\s*\{\s*"""
            r"""location\.replace\(\s*['"]([^'"]+)['"]\s*\+\s*hash\s*\)""", script)
        areas = [key for key in self.pages["directory/"].ids if key.startswith("area-")]
        self.assertTrue(areas)
        self.assertTrue(self.skills)
        bookmarks = {
            "directory/": ["index", "index?area=writing&tier=core", "left-out", "license", *areas],
            "skills/": ["skills", *self.skills],
        }
        for route, keys in bookmarks.items():
            for key in keys:
                with self.subTest(bookmark=key):
                    matches = [dest for pattern, dest in redirects
                               if re.search(pattern, "#" + key, re.ASCII)]
                    self.assertEqual(matches, [route])
                    self.check_link("", matches[0] + "#" + key)
        scorer = re.search(r"""hash\s*===\s*['"]#scorer['"]\s*\)\s*return\s+"""
                           r"""location\.replace\(\s*['"]([^'"]+)['"]\s*\)""", script)
        self.assertIsNotNone(scorer)
        self.assertEqual(scorer.group(1), "review/")
        self.check_link("", scorer.group(1))

    def test_broken_targets_are_rejected(self):
        for href in ("", "#", "#missing", "/skills/", "../review/", "//example.org/",
                     "javascript:void(0)", "https:skills/", "skills/%xx", "%2e%2e/skills/",
                     "review//", "https://example.org:bad/", "skills%2f",
                     "console/#unknown", "review/#demo-unknown", "review/#Z999", "skills/#skill-unknown",
                     "directory/#area-missing?q=code", "compare/#intro "):
            with self.subTest(href=href), self.assertRaises(AssertionError):
                self.check_link("", href)

    def test_examples_are_text(self):
        sample = '<a id="fake" href="missing/">example</a>'
        for tag in ("script", "style", "textarea", "title"):
            with self.subTest(tag=tag):
                page = Page(f'<{tag}>{sample}</{tag}><a href="review/">Review</a>')
                self.assertEqual(page.links, ["review/"])
                self.assertNotIn("fake", page.ids)
