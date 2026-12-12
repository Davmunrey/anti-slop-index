# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Conservative text checks for every filename, including files with no extension."""
import re
from io import StringIO

_CONTROL = re.compile(r"[\x01-\x08\x0b\x0e-\x1f\x7f]")
_EMPTY_LINK = re.compile(r"\[[^\[\]\n]{1,256}\]\([ \t]*\)")
_CSS = re.compile(r"""(?s)/\*.*?(?:\*/|\Z)|"(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*'|\\.|[{}]""")


def _issue(rule, line, column, problem, fix):
    return dict(rule=rule, name=rule, line=line, column=column,
                problem=problem, fix=fix, reference=None)


def inspect_text(source, suffix):
    """Report the first occurrence of each issue type. Never quote a user's text."""
    issues = {}
    markdown = suffix in (".md", ".markdown", ".mdx")
    for number, line in enumerate(StringIO(source, newline=None), 1):
        if line.startswith(("<<<<<<< ", ">>>>>>> ")) and "merge-conflict" not in issues:
            issues["merge-conflict"] = _issue("merge-conflict", number, 1, "Possible unresolved merge marker.",
                                               "Resolve the conflict or verify this is a deliberate example.")
        control = _CONTROL.search(line)
        if control and "control-character" not in issues:
            issues["control-character"] = _issue("control-character", number, control.start() + 1,
                                                  "A nonprinting control character occurs in the text.",
                                                  "Check the encoding and remove unintended characters.")
        if markdown and "empty-link" not in issues:
            match = _EMPTY_LINK.search(line)
            if match:
                issues["empty-link"] = _issue("empty-link", number, match.start() + 1,
                                              "A Markdown link has no destination.",
                                              "Supply the intended URL or keep the label as plain text.")
    if suffix == ".css":
        depth = 0
        start = 0
        for match in _CSS.finditer(source):
            if match[0] == "{":
                if depth == 0:
                    start = match.start()
                depth += 1
            elif match[0] == "}":
                depth -= 1
                if depth < 0:
                    start = match.start()
                    break
        if depth:
            line = source.count("\n", 0, start) + 1
            column = start - source.rfind("\n", 0, start)
            issues["css-block"] = _issue("css-block", line, column, "A CSS block has an unmatched brace.",
                                         "Check the opening and closing braces around this rule.")
    tool = "CSS blocks" if suffix == ".css" else "Markdown links" if markdown else "text hygiene"
    return tool, list(issues.values())
