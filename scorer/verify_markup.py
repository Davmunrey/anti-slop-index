# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Local HTML checks and bounded XML parsing. These checks do not sanitize markup."""
from html.parser import HTMLParser
import re
from xml.etree import ElementTree as ET

_LIMIT = 2 * 1024 * 1024
_TOOLS = {".html": "html", ".htm": "html", ".svg": "svg", ".xml": "xml", ".rss": "xml"}
_ADVICE = {
    "HTML001": ("duplicate-id", "An HTML ID appears more than once.",
                "Give each element a unique ID and update its links and labels."),
    "HTML002": ("missing-alt", "An image has no alt attribute.",
                'Describe the image or use alt="" for a decorative image.'),
    "HTML003": ("unreadable-html", "The HTML reader stopped at a declaration.",
                "Check the declaration and its closing delimiter."),
    "XML001": ("malformed-xml", "The document is not well-formed XML.",
               "Check tag nesting, attribute quotes and escaped characters."),
    "XML002": ("xml-declaration-blocked", "The document declares a DTD or entity.",
               "Remove the DTD and custom entity declarations before checking this file."),
    "XML003": ("xml-too-large", "The XML input exceeds 2 MiB.",
               "Split the document or check it separately with a bounded XML reader."),
    "SVG001": ("svg-root", "The root element is not SVG.",
               "Use an svg root with the SVG namespace or correct the file extension."),
    "SVG002": ("svg-script", "The SVG includes a script element.",
               "Remove the script before using this file as a static illustration."),
}


def _issue(rule, line=1, column=1):
    name, problem, fix = _ADVICE[rule]
    return dict(rule=rule, name=name, line=line, column=column,
                problem=problem, fix=fix, reference=None)


class _HTML(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.issues = []

    def report(self, rule):
        line, offset = self.getpos()
        self.issues.append(_issue(rule, line, offset + 1))

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        identifier = attributes.get("id")
        if identifier:
            if identifier in self.ids:
                self.report("HTML001")
            self.ids.add(identifier)
        if tag == "img" and "alt" not in attributes:
            self.report("HTML002")


class _XMLProblem(ValueError):
    def __init__(self, rule, line=1, column=1):
        self.issue = _issue(rule, line, column)
        super().__init__(self.issue["problem"])


# Ignore literal markup in comments, processing instructions and CDATA. Consume
# unterminated blocks to EOF so a malformed document cannot rescan the same tail.
_TOKENS = re.compile(
    r"<!--.*?(?:-->|\Z)|<\?.*?(?:\?>|\Z)|<!\[CDATA\[.*?(?:\]\]>|\Z)"
    r"|(?P<blocked><!\s*(?:DOCTYPE|ENTITY)\b)|<(?P<tag>[^\s/!?<>]+)", re.S | re.I)


def _xml_tokens(source):
    line, start, previous = 1, 0, 0
    source = source.replace("\r\n", "\n").replace("\r", "\n")
    for match in _TOKENS.finditer(source):
        offset = match.start()
        line += source.count("\n", previous, offset)
        start = max(start, source.rfind("\n", previous, offset) + 1)
        previous = offset
        yield match, line, offset - start + 1


class _NoDTD(ET.TreeBuilder):
    def doctype(self, name, pubid, system):
        raise _XMLProblem("XML002")


class _CheckedXML(ET.XMLParser):
    def __init__(self, source):
        if len(source) > _LIMIT or len(source.encode("utf-8")) > _LIMIT:
            raise _XMLProblem("XML003")
        # Never let the parser reinterpret a NUL-padded string as UTF-16.
        if "\0" in source:
            raise _XMLProblem("XML001")
        if "<!" in source:
            for match, line, column in _xml_tokens(source):
                if match["blocked"]:
                    raise _XMLProblem("XML002", line, column)
        super().__init__(target=_NoDTD())
        self.feed(source)


def parse_xml(source: str) -> ET.Element:
    """Parse at most 2 MiB of XML text without DTDs or custom entity declarations."""
    try:
        return _CheckedXML(source).close()
    except ET.ParseError as error:
        line, offset = error.position
        raise _XMLProblem("XML001", line, offset + 1) from None
    except UnicodeError:
        raise _XMLProblem("XML001") from None


def inspect_markup(source: str, suffix: str):
    """Report selected checks for a known suffix, or None for another file type."""
    tool = _TOOLS.get(suffix.lower())
    if not tool:
        return None
    if tool == "html":
        reader = _HTML()
        try:
            reader.feed(source.replace("\r\n", "\n").replace("\r", "\n"))
            reader.close()
        except (AssertionError, ValueError):
            # Some Python versions raise for an unknown marked section.
            reader.report("HTML003")
        return tool, reader.issues
    try:
        root = parse_xml(source)
    except _XMLProblem as error:
        return tool, [error.issue]
    issues = []
    if tool == "svg":
        wrong_root = root.tag not in ("svg", "{http://www.w3.org/2000/svg}svg")
        for match, line, column in _xml_tokens(source):
            tag = match["tag"]
            if not tag:
                continue
            if wrong_root:
                issues.append(_issue("SVG001", line, column))
                wrong_root = False
            if tag.rsplit(":", 1)[-1] == "script":
                issues.append(_issue("SVG002", line, column))
    return tool, issues
