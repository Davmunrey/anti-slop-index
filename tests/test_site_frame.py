# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""All entry points must reach the same tools and keep the accessible landmarks."""
from html.parser import HTMLParser
from pathlib import Path
import unittest
from urllib.parse import urljoin

DOCS = Path(__file__).resolve().parent.parent / "docs"


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.ids = []
        self.nav = []
        self.in_nav = False
        self.landmarks = []
        self.feed(path.read_text(encoding="utf-8"))
        self.close()

    def handle_starttag(self, tag, attrs):
        data = dict(attrs)
        if "id" in data:
            self.ids.append(data["id"])
        classes = data.get("class", "").split()
        if tag == "nav" and data.get("aria-label") == "Main":
            self.in_nav = True
        if tag == "a" and (self.in_nav or "brand" in classes):
            self.nav.append((data["href"], data.get("aria-current")))
        if tag == "main" or "mast" in classes or "foot" in classes or "paper" in classes:
            self.landmarks.append(tag if tag == "main" else classes[-1] if "paper" not in classes else "paper")

    def handle_endtag(self, tag):
        if tag == "nav":
            self.in_nav = False


class SiteFrameTests(unittest.TestCase):
    def test_every_page_links_to_the_same_destinations(self):
        routes = ["", "setup/", "skills/", "directory/", "review/", "compare/", "bench/"]
        base = "https://davmunrey.github.io/anti-slop-index/"
        target = [base + route for route in routes] + ["https://github.com/Davmunrey/anti-slop-index"]
        for route in routes:
            with self.subTest(route=route):
                page = Page(DOCS / route / "index.html")
                self.assertEqual(len(page.ids), len(set(page.ids)))
                self.assertIn("content", page.ids)
                self.assertEqual([urljoin(base + route, href) for href, _ in page.nav], target)
                self.assertEqual([urljoin(base + route, href) for href, current in page.nav
                                  if current == "page"], [base + route] if route else [])
                self.assertEqual(page.landmarks[:2], ["mast", "main"])
                self.assertIn("paper", page.landmarks)
                self.assertEqual(page.landmarks[-1], "foot")
