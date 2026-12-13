# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Verify the published RSS channel, item identity and directory discovery offline."""
import html
import sys
import unittest
from email.utils import parsedate_to_datetime
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build_site  # noqa: E402
from common import entry_name, entry_url, load_entries  # noqa: E402

SAMPLE = dict(repo="example/tools", added="2026-12-12", domain="code", summary="A guide to code review.",
              stats={"stars": 500})


class FeedTests(unittest.TestCase):
    def test_published_channel_matches_the_catalog(self):
        sources = [e for _, e in load_entries()]
        entries = [e for e in sources if e.get("repo") and (e.get("stats") or {}).get("stars", 0) >= 500]
        published = (build_site.DOCS / "feed.xml").read_bytes()
        self.assertEqual(published, build_site.feed(reversed(sources)))
        root = build_site.parse_xml(published.decode("utf-8"))
        self.assertEqual((root.tag, root.get("version")), ("rss", "2.0"))
        channel = root.find("channel")
        self.assertEqual(channel.findtext("link"), build_site.SITE_URL + "directory/")
        self.assertTrue(channel.findtext("title"))
        self.assertTrue(channel.findtext("description"))
        self.assertEqual(channel.findtext("copyright"), build_site.CREDIT)
        link = channel.find("{http://www.w3.org/2005/Atom}link")
        self.assertEqual(link.get("rel"), "self")
        self.assertEqual(link.get("href"), build_site.SITE_URL + "feed.xml")
        items = channel.findall("item")
        dates = sorted((entry["added"] for entry in entries), reverse=True)[:50]
        self.assertEqual([parsedate_to_datetime(i.findtext("pubDate")).date().isoformat()
                          for i in items], dates)
        self.assertEqual(channel.findtext("pubDate"), items[0].findtext("pubDate"))
        self.assertEqual(len({i.findtext("guid") for i in items}), len(items))
        catalog = {entry_url(entry): entry for entry in entries}
        for item in items:
            entry = catalog[item.findtext("link")]
            self.assertEqual(item.findtext("title"), entry_name(entry))
            self.assertEqual(html.unescape(item.findtext("description")), entry["summary"])
            self.assertEqual(item.findtext("category"), entry["domain"])
            self.assertEqual(item.find("guid").get("isPermaLink"), "false")

    def test_same_day_order_and_identity_survive_edits_and_rebuilds(self):
        def items(*entries):
            return build_site.parse_xml(build_site.feed(entries).decode("utf-8")).findall("channel/item")

        a = dict(SAMPLE, path="skills/a")
        b = dict(SAMPLE, path="skills/b")
        first, second = items(b, a)
        self.assertEqual(first.findtext("link"), entry_url(a))
        self.assertEqual(first.findtext("pubDate"), "Sat, 12 Dec 2026 00:00:00 GMT")
        self.assertNotEqual(first.findtext("guid"), second.findtext("guid"))
        revised = dict(a, title="New name", summary="Edited.", stats={"stars": 900}, added="2026-12-13")
        self.assertEqual(first.findtext("guid"), items(revised)[0].findtext("guid"))

    def test_untrusted_text_stays_text_in_xml_and_rendered_descriptions(self):
        sample = dict(SAMPLE, url="https://example.org/?a=1&b=2", domain="docs", added="2026-12-12",
                      title='Notes <&> "café"', summary='Review </item><img src="x"> & 日本語')
        item = build_site.parse_xml(build_site.feed([sample]).decode("utf-8")).find("channel/item")
        self.assertEqual(item.findtext("link"), sample["url"])
        self.assertEqual(item.findtext("title"), sample["title"])
        self.assertNotIn("<", item.findtext("description"))
        self.assertEqual(html.unescape(item.findtext("description")), sample["summary"])
        with self.assertRaises(ValueError):
            build_site.feed([dict(sample, url="javascript:void(0)")])
        with self.assertRaises(ET.ParseError):
            build_site.feed([dict(sample, summary="Invalid\x00control")])

    def test_directory_has_a_visible_link_and_discovery_metadata(self):
        page = build_site.directory()
        head, body = page.split("</head>", 1)
        self.assertRegex(head, r'<link rel="alternate" type="application/rss\+xml" [^>]+href="\.\./feed\.xml"')
        self.assertRegex(body, r'<a [^>]*href="\.\./feed\.xml"[^>]*>[^<]+RSS</a>')
        self.assertNotIn("feed.xml", build_site.build())

    def test_site_checks_detect_stale_feed_bytes(self):
        with patch.object(build_site, "feed", return_value=b"changed"):
            self.assertEqual(build_site.stale_files()[build_site.DOCS / "feed.xml"], b"changed")
