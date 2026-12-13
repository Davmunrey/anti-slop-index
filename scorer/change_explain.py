# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Describe evidence from one bounded unified diff. Never copy source into a review."""
from pathlib import PurePosixPath
import re
from typing import Optional

MAX_PATCH = 64 * 1024
MAX_LINES = 2048
MAX_SECTIONS = 32
_HUNK = re.compile(r"@@ -([0-9]{1,9})(?:,([0-9]{1,9}))? \+([0-9]{1,9})(?:,([0-9]{1,9}))? @@.*")
_CODE = frozenset((".py .pyi .js .jsx .cjs .mjs .ts .tsx .mts .cts .java .kt .cs .swift .c .h .cc .cpp "
                   ".hpp .go .php .rs .rb .scala .dart .vue .svelte").split())
_TEST = re.compile(r"(?:^|/)(?:tests?|__tests__)/|(?:^|/)test_|[._](?:test|spec)\.")
_ASSERT = re.compile(r"(?:assert\b|(?:self\.)?assert[A-Z]\w*\(|expect\()")
# Only count a parenthesized const initializer (group 2) when an arrow follows it.
_SIGNATURE = re.compile(
    r"(?:(?:export )?(?:async )?(?:def|function) ([\w$]+)\s*|(?:export )?const ([\w$]+)\s*=\s*)"
    r"\(([^(){}\[\]<>\x22'`]{0,400})\)(?(2)(?:\s*:\s*[\w.$]+)?\s*=>)")
_EXPR = re.compile(
    r"((?:return\s+|(?:if|while)\b\s*|(?:(?:let|const|var) )?[\w.$]+\s*=\s*)?\(?)"
    r"([\w.$]+)\s*(>=|<=|>|<|\+|-|\*|/)\s*([\w.$]+)(\)?\s*[:;{]?)")
_MATH = {"+": "addition", "-": "subtraction", "*": "multiplication", "/": "division"}
_BOUNDARY = "Test one value below the threshold, one at it and one above it."
_CALLERS = "Check existing calls against the new signature, including callers outside the diff."
_ACTION = {"added": "Added", "removed": "Removed", "renamed": "Renamed", "copied": "Copied"}


def is_code(path: str) -> bool:
    """Identify suffixes where this module can recognize source-level changes."""
    return PurePosixPath(path).suffix.lower() in _CODE


def hunk_label(index: int, section: dict) -> str:
    return f'Hunk {index:d} (@@ -{section["old_start"]:d} +{section["new_start"]:d} @@)'


def repeats_overview(part: dict, change: dict) -> bool:
    """Keep specific line evidence visible even when the file has the same summary."""
    return "line" not in part and part["summary"] == change["summary"] and part["check"] == change["check"]


def _edits(lines):
    """Keep replacements within a contiguous edit. Never pair lines across hunks or context."""
    old, new, pairs = [], [], []
    previous = prior = ""
    line = None
    ranges = []
    before = after = 0
    if len(lines) >= 2 and lines[0].startswith("--- ") and lines[1].startswith("+++ "):
        lines = lines[2:]
    rows = [row for row in lines if row != r"\ No newline at end of file"]
    for i, row in enumerate(rows):
        if row.startswith("@@"):
            header = _HUNK.fullmatch(row)
            if not header or before or after or (not ranges and (old or new)):
                return None
            before, after = int(header[2] or 1), int(header[4] or 1)
            line = int(header[3])
            if (not line and after) or (not int(header[1]) and before):
                return None
            ranges.append((int(header[1]), line, len(old), len(new), len(pairs)))
        elif row.startswith(("-", "+", " ")):
            if row.startswith("-"):
                old.append(row[1:].strip())
            elif row.startswith("+"):
                value = row[1:].strip()
                new.append(value)
                if (previous.startswith("-") and not prior.startswith(("-", "+"))
                        and (i + 1 == len(rows) or not rows[i + 1].startswith(("-", "+")))):
                    pairs.append((old[-1], value, line))
            if line is not None:
                before -= int(not row.startswith("+"))
                after -= int(not row.startswith("-"))
                line += int(not row.startswith("-"))
        else:
            return None
        prior, previous = previous, row
    if before or after:
        return None
    return old, new, pairs, ranges


def _expression(old, new):
    """Allow a Python inline suite or a single return inside braces."""
    for prefix, suffix in ((": ", ""), ("{ ", "}")):
        if all(value.startswith(prefix) and value.endswith(suffix) for value in (old, new)):
            old, new = (v.removeprefix(prefix).removesuffix(suffix).strip() for v in (old, new))
    a, b = _EXPR.fullmatch(old), _EXPR.fullmatch(new)
    if a and b and (a[1], a[2], a[5]) == (b[1], b[2], b[5]):
        left, right = a[3], b[3]
        if a[4] == b[4] and left != right:
            if left in _MATH and right in _MATH:
                return (f"An expression switches from {_MATH[left]} to {_MATH[right]}.",
                        "Check a nonzero example against an independently calculated result.")
            if left[0] == right[0]:
                action = "includes" if right.endswith("=") else "excludes"
                return f"A comparison now {action} equality.", _BOUNDARY
            if left not in _MATH and right not in _MATH:
                return "A comparison reverses direction.", _BOUNDARY
        if left == right and left not in _MATH and a[4] != b[4] and a[4].isdigit() and b[4].isdigit():
            return "A comparison uses a different numeric threshold.", _BOUNDARY


def _replacement(old, new):
    a, b = _SIGNATURE.match(old), _SIGNATURE.match(new)
    if not a or not b or a.groups()[:2] != b.groups()[:2]:
        return _expression(old, new)
    if a[3].replace(" ", "") == b[3].replace(" ", ""):
        # Compare a one-line body only when both sides use the same declaration.
        tails = [text[match.end():].strip() for text, match in ((old, a), (new, b))]
        return _expression(*tails)
    before, after = ([x.strip() for x in args.split(",") if x.strip() not in ("", "*", "/")]
                     for args in (a[3], b[3]))
    if len(before) != len(after):
        return f"A function's parameter count changes from {len(before)} to {len(after)}.", _CALLERS
    if old.startswith(("def ", "async def ")) and re.search(r"(?:^|,)\s*\*\s*,", b[3]) and "*" not in a[3]:
        return "A function now requires keywords for some parameters.", _CALLERS
    return "A function's parameter list changes.", _CALLERS


def _category(path):
    if path.startswith(".github/workflows/"):
        return "a GitHub Actions workflow", "Check triggers, token permissions and which revision the jobs run."
    name = PurePosixPath(path)
    if name.suffix == ".sql" or "migrations" in name.parts:
        return "a database script", "Test on a copy with existing rows and verify rollback."
    if _TEST.search(path):
        return "a test file", "Run the affected tests before and after the change."
    if name.suffix in (".md", ".mdx", ".rst", ".adoc"):
        return "documentation", "Follow the changed instructions and verify links."
    if name.suffix in (".toml", ".yml", ".yaml", ".json", ".ini", ".env"):
        return "configuration or data", "Validate the schema and compare the effective settings."
    if is_code(path):
        return "a source file", "Compare the affected behavior on a normal input and a failing one."
    return "a file", "Inspect both revisions with the native viewer or validator."


def explain(path: str, status: str, patch: Optional[str]) -> dict:
    """Return a review lead per path and per hunk for files with multiple hunks."""
    if status == "mode":
        return {"summary": "Only the executable bit changes.",
                "check": "Check how the file is invoked in a fresh checkout."}
    path = path.lower()
    category, check = _category(path)
    if status == "removed":
        check = ("Confirm the behavior is still tested elsewhere." if category == "a test file" else
                 "Check remaining imports, links and references to the deleted path.")
    elif status == "renamed":
        check = "Check imports and links that still point to the former path."
    fallback = {"summary": f"{_ACTION.get(status, 'Changed')} {category}.", "check": check}
    if not isinstance(patch, str) or not patch or len(patch) > MAX_PATCH or patch.count("\n") >= MAX_LINES:
        return fallback
    changes = _edits(patch.rstrip("\n").replace("\r\n", "\n").split("\n"))
    if not changes:
        return fallback
    old, new, pairs, ranges = changes
    code = status not in ("removed", "renamed") and is_code(path)
    tests = category == "a test file"
    result = _describe(fallback, code, tests, old, new, pairs)
    result["hunks"] = len(ranges)
    if len(ranges) > 1:
        # Slice the validated edits at each hunk boundary, retaining original line numbers.
        result["sections"] = []
        end = (0, 0, len(old), len(new), len(pairs))
        for index, start in enumerate(ranges[:MAX_SECTIONS]):
            stop = ranges[index + 1] if index + 1 < len(ranges) else end
            old_start, new_start, i, j, k = start
            section = _describe(fallback, code, tests, old[i:stop[2]], new[j:stop[3]], pairs[k:stop[4]])
            section.update(old_start=old_start, new_start=new_start)
            result["sections"].append(section)
        if len(ranges) > MAX_SECTIONS:
            result["sections_omitted"] = len(ranges) - MAX_SECTIONS
    return result


def _describe(fallback, code, tests, old, new, pairs):
    result = dict(fallback, added=len(new), removed=len(old))
    if not code:
        return result
    if tests:
        delta = sum(bool(_ASSERT.match(s)) for s in new) - sum(bool(_ASSERT.match(s)) for s in old)
        if delta:
            direction = "more" if delta > 0 else "fewer"
            result.update(summary=f"The patch has {direction} assertion lines.",
                          check="Verify that the test fails on the regression and passes with the fix.")
        return result
    for before, after, line in pairs:
        evidence = _replacement(before, after)
        if evidence:
            result["summary"], result["check"] = evidence
            if line:
                result["line"] = line
            return result
    delta = sum(bool(_SIGNATURE.match(s)) for s in new) - sum(bool(_SIGNATURE.match(s)) for s in old)
    if delta:
        direction = "more" if delta > 0 else "fewer"
        result.update(summary=f"The patch has {direction} function declarations.",
                      check="Verify affected callers and run the relevant tests.")
    return result
