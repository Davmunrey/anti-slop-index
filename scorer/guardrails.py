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


QUESTIONS = 4  # A long list makes a small model answer none of them well.
_SEARCH = re.compile(r"\.(?:find|rfind|indexOf|lastIndexOf|search|Index|IndexByte|LastIndex|LastIndexByte)\(")
_ASSIGNED = re.compile(r"([A-Za-z_$][\w$.]*)\s*(?::[^=]+)?:?=(?!=)")
_LOOKUP = re.compile(r"([A-Za-z_$][\w$.]*)\.get\(")
_CAST = re.compile(r"\(\([A-Z][\w<>, ?]*\)\s*\w|=\s*\([A-Z][\w<>, ?]*\)\s*\w|\.\([*\w.]+\)|\.unwrap\(\)|\bas [A-Z]\w+")
_LOOP = re.compile(r"^\s*(?:while\b|loop\s*\{|for\s*\{|for\s*\(\s*;\s*;|do\s*\{)")
_INDEX = re.compile(r"([A-Za-z_$][\w$.]*)\[(i|j|k|n|idx|index|pos|offset)\]")
_CONDITION = re.compile(r"^[\s})]*(?:else\s+)?(?:if|elif|unless|while)\b|&&|\|\||\.filter\(| \? .+ : | if .+ else ")
_MATCH = re.compile(r"\.(?:includes|contains|startsWith|endsWith|startswith|endswith|test|match|replace|HasPrefix|"
                    r"HasSuffix|Contains|TrimSuffix|TrimPrefix)\(")
_CALL = re.compile(r"([A-Za-z_$][\w$]*)\s*\(")
_STATEMENT = re.compile(r"^\s*(?:await\s+)?([A-Za-z_$][\w$.]*)\(.*\);?\s*$")
_REMARK = re.compile(r"^\s*(?://|#|\*|/\*|\"\"\"|(?:\w+\.)*(?:log|logger|console|slog)\.)")
_KEYWORDS = _COMMON | {"if", "for", "elif", "switch", "catch", "match", "and", "or", "not", "in", "range", "len",
                       "def", "fn", "new", "print", "assert"}


def _quote(row):
    row = " ".join(row.split())
    return "`" + (row if len(row) <= 100 else row[:97] + "...").replace("`", "'") + "`"


def questions(patch, limit=QUESTIONS):
    """Return questions about what this hunk changes, for the model to answer before it reports anything.

    Each one comes from the text of the change and names the code it asks about. A question is no evidence of a
    defect. It points a small model at the case that a review most often misses in that kind of change.
    """
    before = [row for row in _side(patch, "-") if row.strip() and not _REMARK.match(row)]
    after = [row for row in _side(patch, "+") if row.strip() and not _REMARK.match(row)]
    asked = []

    def ask(text):
        if text not in asked:
            asked.append(text)

    def conditions(rows):
        # A condition that opens a bracket at the end of its line goes on in the next ones.
        return [row if not row.rstrip().endswith("(") else " ".join(rows[n:n + 3])
                for n, row in enumerate(rows) if _CONDITION.search(row)]

    old, new = conditions(before), conditions(after)
    if old and new:
        ask(f"The condition {_quote(old[0])} became {_quote(new[0])}. Which value passes one and not the other, "
            "and is the new result right for it?")
    elif old:
        ask(f"The change drops the condition {_quote(old[0])}. Which value did it handle, and what happens to that "
            "value now?")
    for row in after:
        if _LOOP.match(row):
            ask(f"Which input makes {_quote(row)} repeat without moving forward, or never stop?")
        name = _ASSIGNED.search(row)
        if _SEARCH.search(row):
            ask(f"What happens after {_quote(row)} when nothing is found?"
                + (f" Follow {_quote(name[1])} to each use." if name else ""))
        elif _LOOKUP.search(row) or _CAST.search(row):
            ask(f"What happens at {_quote(row)} when the value is missing or of another type?")
        index = _INDEX.search(row)
        if index:
            ask(f"Can {_quote(index[2])} pass the end of {_quote(index[1])}, for example when it is shorter than the "
                "list the loop walks?")
        if _MATCH.search(row):
            ask(f"Which text that the author did not mean also matches at {_quote(row)}?")
    called = set(_CALL.findall("\n".join(after)))
    gone = [n for n in dict.fromkeys(_CALL.findall("\n".join(before))) if n not in called and n not in _KEYWORDS]
    if gone:
        ask(f"The change no longer calls {', '.join(_quote(n) for n in gone[:3])}. What did that do for a case that "
            "the new code leaves out?")
    if not old and new:
        ask(f"Which case does {_quote(new[0])} send the wrong way: empty, missing, zero, or already handled?")
    calls = [row for row in after if _CALL.search(row) and _CALL.search(row)[1] not in _KEYWORDS]
    alone = [row for row in calls if _STATEMENT.match(row)]
    if alone or (calls and not asked):
        ask(f"{_quote((alone or calls)[0])} now runs at this point. What must have happened before it, and what if "
            "that has not happened yet or it runs twice?")
    return asked[:limit]
