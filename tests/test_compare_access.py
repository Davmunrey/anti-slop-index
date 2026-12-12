# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Keyboard paths and screen reader labels in the generated comparison page."""
from html.parser import HTMLParser
from pathlib import Path
import unittest


class Controls(HTMLParser):
    def __init__(self):
        super().__init__()
        self.nodes = {}
        self.labels = set()
        self.votes = []
        self.ids = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids.append(attrs["id"])
            self.nodes[attrs["id"]] = dict(attrs, tag=tag)
        if tag == "label" and "for" in attrs:
            self.labels.add(attrs["for"])
        if tag == "input" and attrs.get("name") == "choice":
            self.votes.append(attrs)


class CompareAccess(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = Path(__file__).resolve().parents[1] / "docs" / "compare" / "index.html"
        cls.page = Controls()
        cls.page.feed(source.read_text(encoding="utf-8"))
        cls.page.close()
        cls.nodes = cls.page.nodes

    def test_pair_focus_describes_area_and_live_progress(self):
        self.assertEqual(len(self.page.ids), len(set(self.page.ids)))
        self.assertEqual(self.nodes["where"]["tabindex"], "-1")
        self.assertEqual(self.nodes["where"]["aria-describedby"].split(), ["area-name", "count"])
        self.assertIn("area-name", self.nodes)
        for key in ("count", "vote-status"):
            self.assertEqual(self.nodes[key]["role"], "status")
            self.assertEqual(self.nodes[key]["aria-atomic"], "true")

    def test_vote_can_be_reached_before_either_reply(self):
        ids = self.page.ids
        self.assertLess(ids.index("where"), ids.index("jump-vote"))
        for side in ("A", "B"):
            self.assertLess(ids.index("jump-vote"), ids.index("reply-" + side))
        keys = {key: item["aria-keyshortcuts"] for key, item in self.nodes.items()
                if "aria-keyshortcuts" in item}
        self.assertEqual(keys, {"jump-vote": "Alt+Shift+V", "prev": "Alt+Shift+P",
                                "next": "Alt+Shift+N"})

    def test_correction_is_separate_from_advancing_or_deleting_all_votes(self):
        for key in ("jump-vote", "clear-choice", "view-answers", "back-to-pairs"):
            self.assertEqual(self.nodes[key]["type"], "button")
        self.assertEqual(self.nodes["next"]["type"], "submit")
        self.assertEqual(self.nodes["review-pair"]["tag"], "select")
        self.assertIn("review-pair", self.page.labels)
        self.assertLess(self.page.ids.index("review-pair"), self.page.ids.index("back-to-pairs"))
        self.assertLess(self.page.ids.index("back-to-pairs"), self.page.ids.index("clear"))

    def test_native_radio_values_stay_blind_and_compatible_with_exports(self):
        self.assertEqual([vote["value"] for vote in self.page.votes], ["A", "B", "none"])
        for vote in self.page.votes:
            self.assertEqual(vote["type"], "radio")
            if vote["value"] != "none":
                self.assertEqual(vote["aria-label"], "Reply " + vote["value"])
