# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Verify markup diagnostics and the shared XML input boundary offline."""
import unittest
from unittest.mock import patch

from scorer import verify_markup as markup


class Markup(unittest.TestCase):
    def test_scopes_and_html_locations(self):
        self.assertIsNone(markup.inspect_markup("<img>", ".md"))
        self.assertEqual(markup.inspect_markup('<img alt=""><img ALT="Map">', ".htm"), ("html", []))
        source = ('<header id="private"></header>\r\n  <IMG id="private" src="secret"/>'
                  '\r<script>const example = "<img>";</script><div id="Private"></div>')
        tool, issues = markup.inspect_markup(source, ".HTML")
        self.assertEqual(tool, "html")
        self.assertEqual([i["rule"] for i in issues], ["HTML001", "HTML002"])
        for issue in issues:
            self.assertEqual((issue["line"], issue["column"]), (2, 3))
            self.assertRegex(issue["name"], r"^[a-z-]+$")
            self.assertTrue(issue["problem"] and issue["fix"])
            self.assertIsNone(issue["reference"])
        self.assertNotIn("private", str(issues))
        self.assertNotIn("secret", str(issues))

    def test_html_reader_does_not_repeat_an_exception_with_source_text(self):
        with patch.object(markup.HTMLParser, "feed", side_effect=AssertionError("private")):
            _, issues = markup.inspect_markup("<![private]>", ".html")
        self.assertEqual(issues[0]["rule"], "HTML003")
        self.assertNotIn("private", str(issues))

    def test_xml_and_feed_text_remain_data(self):
        xml = ('<?xml version="1.0"?><rss><item>Heat &amp; light</item>'
               '<!-- <!DOCTYPE example> --><note><![CDATA[<!ENTITY sample>]]></note></rss>')
        root = markup.parse_xml(xml)
        self.assertEqual(root.findtext("item"), "Heat & light")
        self.assertEqual(root.findtext("note"), "<!ENTITY sample>")
        for suffix in (".xml", ".rss"):
            self.assertEqual(markup.inspect_markup(xml, suffix), ("xml", []))

    def test_rejects_declarations_before_constructing_the_tree(self):
        for declaration in ('<!DOCTYPE svg SYSTEM "private">', '<!ENTITY value "private">'):
            with self.subTest(declaration=declaration), patch.object(markup, "_NoDTD") as target:
                doc = '<?xml version="1.0"?>\n  ' + declaration + '<svg/>'
                with self.assertRaises(ValueError) as error:
                    markup.parse_xml(doc)
                self.assertNotIn("private", str(error.exception))
                _, issues = markup.inspect_markup(doc, ".svg")
                self.assertEqual(issues[0]["rule"], "XML002")
                self.assertEqual((issues[0]["line"], issues[0]["column"]), (2, 3))
                self.assertNotIn("private", str(issues))
                target.assert_not_called()

    def test_parser_target_also_rejects_doctypes(self):
        with self.assertRaises(ValueError):
            markup._NoDTD().doctype("example", None, None)

    def test_byte_limit_holds_before_newline_normalization(self):
        size = 2 * 1024 * 1024
        exact = "<a>" + " " * (size - 7) + "</a>"
        self.assertEqual(markup.parse_xml(exact).tag, "a")
        for extra in ("  ", "é", "\r\n"):
            source = exact.replace(" ", extra, 1)
            with self.subTest(extra=extra):
                _, issues = markup.inspect_markup(source, ".rss")
                self.assertEqual(issues[0]["rule"], "XML003")

    def test_invalid_xml_returns_safe_one_based_positions(self):
        _, issues = markup.inspect_markup("<private>\n  </wrong>", ".xml")
        self.assertEqual(issues[0]["rule"], "XML001")
        self.assertEqual((issues[0]["line"], issues[0]["column"]), (2, 5))
        self.assertNotIn("private", str(issues))
        for source in ("<a>\0</a>", "<a>\ud800</a>", "<a>", ""):
            with self.subTest(source=source), self.assertRaises(ValueError):
                markup.parse_xml(source)

    def test_svg_scripts_have_positions_and_ignore_non_element_text(self):
        source = ('<svg xmlns="http://www.w3.org/2000/svg" xmlns:s="http://www.w3.org/2000/svg">'
                  '\n<!-- <script/> --><?example <script/>?><desc><![CDATA[<script/>]]></desc>'
                  '\r\n  <s:script>private</s:script>\r<script/>\n</svg>')
        tool, issues = markup.inspect_markup(source, ".svg")
        self.assertEqual(tool, "svg")
        self.assertEqual([(i["rule"], i["line"], i["column"]) for i in issues],
                         [("SVG002", 3, 3), ("SVG002", 4, 1)])
        self.assertNotIn("private", str(issues))

    def test_svg_requires_the_right_root(self):
        self.assertEqual(markup.inspect_markup("<svg><path/></svg>", ".svg"), ("svg", []))
        _, issues = markup.inspect_markup("<script/>", ".svg")
        self.assertEqual([i["rule"] for i in issues], ["SVG001", "SVG002"])
        for other in ("<html/>", '<svg xmlns="urn:other"/>'):
            _, issues = markup.inspect_markup("<!-- icon -->\n " + other, ".svg")
            self.assertEqual(issues[0]["rule"], "SVG001")
            self.assertEqual((issues[0]["line"], issues[0]["column"]), (2, 2))
