# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Privacy boundaries that a successful browser session alone cannot verify."""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import compare_page  # noqa: E402
import review_page  # noqa: E402


class DraftPrivacy(unittest.TestCase):
    def test_editor_and_scoring_worker_avoid_persistent_storage(self):
        for script in ("editor.js", "share.js", "worker.js", "score.js"):
            with self.subTest(script=script):
                self.assertNotRegex(review_page.read(script),
                                    r"\b(localStorage|sessionStorage|indexedDB|caches|cookie)\b")

    def test_preview_messages_only_exchange_example_ids_and_close_requests(self):
        home = (ROOT / "scripts" / "landing.js").read_text(encoding="utf-8")
        editor = review_page.read("editor.js")
        # A local worker receives the draft. Only the two window messages cross frames.
        outgoing = re.findall(r"([\w.]+\.postMessage\([^;]+\));", home + editor)
        self.assertEqual([re.sub(r"\s+", "", call) for call in outgoing], [
            "frame.contentWindow.postMessage({example:link.hash.slice(6)},location.origin)",
            "job.postMessage({text,domain:area,rules:bundle[area]})",
            "window.parent.postMessage({closeEditor:true},location.origin)",
        ])
        self.assertIn("event.origin===location.origin&&event.source===frame.contentWindow",
                      re.sub(r"\s+", "", home))
        self.assertIn("event.source!==window.parent||event.origin!==location.origin",
                      re.sub(r"\s+", "", editor))
        self.assertIn("Object.hasOwnProperty.call(samples, area)", editor)


class ComparisonPrivacy(unittest.TestCase):
    def test_reply_frames_get_an_opaque_origin_before_receiving_content(self):
        # Pages need scripts for charts. Decks need no permissions.
        script = re.sub(r"\s+", "", compare_page.JS)
        self.assertIn("f.setAttribute('sandbox',cls==='page'?'allow-scripts':'');"
                      "f.srcdoc=reply.doc;", script)
        self.assertNotIn("allow-same-origin", script)

    def test_comparison_names_external_hosts_in_its_explanation(self):
        page = (ROOT / "docs" / "compare" / "index.html").read_text(encoding="utf-8")
        # URLs in serialized reply data must not count as a disclosure.
        markup = page.split("<script", 1)[0]
        for host in compare_page.outside_hosts(compare_page.page_data()):
            with self.subTest(host=host):
                self.assertIn(host, markup)
