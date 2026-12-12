# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Verify the standalone editor's file picker, accessibility and privacy boundaries."""
import sys
import unittest
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build_site  # noqa: E402
import review_page  # noqa: E402


class EditorControls(HTMLParser):
    def __init__(self):
        super().__init__()
        self.controls = {}
        self.forms = []
        self.policy = ""
        self.feed(review_page.build(build_site.BASE_CSS, build_site.MARK, build_site.CREDIT))
        self.close()

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if "id" in values:
            self.controls[values["id"]] = (tag, values)
        if tag == "form":
            self.forms.append(values)
        if tag == "meta" and values.get("http-equiv") == "Content-Security-Policy":
            self.policy = values["content"]


class LocalDraftTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.editor = EditorControls()

    def test_picker_accepts_a_single_text_or_markdown_file(self):
        tag, picker = self.editor.controls["localFile"]
        self.assertEqual((tag, picker["type"]), ("input", "file"))
        self.assertEqual(set(picker["accept"].split(",")), {".txt", ".md", ".mdx"})
        self.assertNotIn("multiple", picker)
        self.assertNotIn("name", picker)
        self.assertEqual(picker["autocomplete"], "off")

    def test_keyboard_button_has_help_and_errors_are_announced(self):
        tag, button = self.editor.controls["openFile"]
        self.assertEqual((tag, button["type"]), ("button", "button"))
        self.assertNotIn("hidden", button)
        self.assertNotIn("disabled", button)
        self.assertIn(button["aria-describedby"], self.editor.controls)
        self.assertEqual(self.editor.controls["fileAlert"][1]["role"], "alert")

    def test_no_upload_form_or_network_access(self):
        self.assertFalse(self.editor.forms)
        self.assertIn("connect-src 'none'", self.editor.policy)
        self.assertIn("form-action 'none'", self.editor.policy)
        self.assertIn("default-src 'none'", self.editor.policy)
        self.assertNotIn("form", self.editor.controls["localFile"][1])

    def test_reports_never_receive_the_file_handle_or_name(self):
        sources = [review_page.read("share.js"), review_page.read("worker.js")]
        sources.append(review_page.read("editor.js").split("$('export').onclick", 1)[1]
                       .split("link.click()", 1)[0])
        for source in sources:
            self.assertNotRegex(source, r"localFile|openDraft|picker|\.files\b|\.name\b")
