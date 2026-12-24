# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Decide without a model which findings of a model review deserve a comment, and what code the model reads.

Each guardrail is a plain rule about one finding and the hunk it sits in, so a person can read why a finding was
held back. A rule stays only while it removes more wrong findings than right ones on development cases.
"""
import re

from . import advise

_NAME = re.compile(r"[A-Za-z_$][\w$]*")
_GENERIC = re.compile(r"\s*(?:verify|check|ensure|confirm|make sure)\b", re.IGNORECASE)
_UNHANDLED = re.compile(r"\b(?:may|might|could|does|do) not (?:\w+ )?(?:properly |correctly |fully )?"
                        r"(?:handle|account for|cover|check)\b", re.IGNORECASE)
_EMPTY = re.compile(r"\b(?:undefined|null|None|nil)\b")
_GUARD = re.compile(r"\b(?:undefined|null|None|nil|if|unless|typeof)\b|\?\.|\?\?|&&|\|\|")
_COMMON = {"const", "return", "function", "this", "self", "else", "true", "false", "null", "None", "undefined",
           "string", "number", "import", "from", "public", "private", "static", "void", "async", "await", "func",
           "class", "type", "case", "break", "throw", "final", "super", "with", "while"}
CONTEXT_BYTES = 6 * 1024
REACH = 40  # Lines of the new file before and after a hunk.
USES = 12  # Other places in the file that use a name the hunk changes.


def _side(patch, mark):
    skip = mark * 3 + " "
    return [row[1:] for row in patch.split("\n") if row.startswith(mark) and not row.startswith(skip)]


def reasons(finding, patch, samples=3):
    """Return the names of the guardrails that hold a finding back. An empty list lets it through."""
    held = []
    if samples > 1 and finding.get("votes", 1) < 2:
        held.append("one-sample")  # The other samples read the same code and did not report the line.
    if _GENERIC.match(finding.get("test", "")):
        held.append("generic-check")
    if _UNHANDLED.search(finding["claim"]):
        held.append("vague-gap")  # "May not handle X" names no input that fails.
    if _EMPTY.search(finding["claim"]) and not _GUARD.search("\n".join(_side(patch, "-"))):
        held.append("empty-value")  # The change removed no condition, so the value was as empty before it.
    return held


def one_per_hunk(findings, hunk_of):
    """Keep the finding with the most votes in each hunk. The others usually restate it or guess."""
    best = {}
    for finding in sorted(findings, key=lambda f: -f.get("votes", 1)):
        best.setdefault(hunk_of(finding), finding)
    kept = {id(f) for f in best.values()}
    return [f for f in findings if id(f) in kept]


def context(source, patch, limit=CONTEXT_BYTES):
    """Return unchanged code that helps to judge a hunk: the lines around it and other uses of names it changes."""
    lines = advise._git_lines(source)
    new = advise._new_side({"patch": patch})[0]
    if not new:
        return ""
    first, last = min(new), max(new)
    before, after = _side(patch, "-"), _side(patch, "+")
    old_names, new_names = set(_NAME.findall("\n".join(before))), set(_NAME.findall("\n".join(after)))
    changed = {n for n in (old_names ^ new_names) if len(n) > 3 and n not in _COMMON}
    uses = [n for n, line in enumerate(lines, 1)
            if not first - REACH <= n <= last + REACH and changed & set(_NAME.findall(line))][:USES]

    def show(numbers):
        rows, previous = [], None
        for n in numbers:
            if previous is not None and n != previous + 1:
                rows.append("...")
            rows.append(f"{n}: {lines[n - 1]}")
            previous = n
        return "\n".join(rows)

    near = {n for use in uses for n in range(max(1, use - 1), min(len(lines), use + 1) + 1)}
    reach = REACH
    while True:
        around = {n for n in range(max(1, first - reach), min(len(lines), last + reach) + 1)} - set(new)
        text = show(sorted(around | near))
        if len(text.encode()) <= limit:
            return text
        if reach:
            reach //= 2
        elif near:
            near = set(sorted(near)[:len(near) // 2])
        else:
            return ""
