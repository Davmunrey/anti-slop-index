# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Suggest reviewing substantial repeated code in the files selected for this run."""
from collections import deque
from hashlib import blake2b
from io import StringIO
from pathlib import PurePosixPath
import re

MIN_LINES = 10
MIN_CHARS = 300
MAX_SOURCE = 512 * 1024
MAX_REVIEW = 8 * 1024 * 1024
MAX_WINDOWS = 100_000
MAX_PER_FILE = 10
_CODE = set((".py .js .jsx .cjs .mjs .ts .tsx .cts .mts .vue .svelte .go .java .kt .kts .scala "
             ".cs .swift .rs .rb .php .c .cc .cpp .cxx .h .hh .hpp .m .mm .dart .lua .sh .bash").split())
_IGNORE = {"node_modules", "vendor", "dist", "build", "coverage", "generated", "__generated__",
           "fixtures", "__fixtures__", "__snapshots__"}
_ARTIFACT = re.compile(r"\.(?:min|gen|generated|designer|pb|config|g)\.|\.d\.[cm]?ts$")
_GENERATED = re.compile(r"(?im)^[ \t]*(?:#|//|/\*|\*)[ \t]*(?:@generated|auto[- ]generated|code generated\b|do not edit\b)")
_HEADER = re.compile(r"(?:import|package|using|use|require|include|namespace|export\s+\*|from\s+\S+\s+import)\b")
_WORD = re.compile(r"\w")
_MARKS = re.compile(r'"""|' + "'''" + r"|`|/\*")
_LUA_COMMENT = re.compile(r"--\[(=*)\[")


def _lines(source, suffix):
    """Keep exact inner spacing and physical locations. A None breaks the current run."""
    closing = None
    for number, raw in enumerate(StringIO(source, newline=None), 1):
        text = raw.strip()
        # A leading -- can change a counter. Only Lua uses it for comments.
        if not closing and suffix == ".lua" and text.startswith("--"):
            opener = _LUA_COMMENT.match(text)
            if not opener:
                continue
            closing = "]" + opener[1] + "]"
            text = text[opener.end():]
        if closing:
            _, found, tail = text.partition(closing)
            if found:
                closing = None
                if tail.strip():
                    yield None
            continue
        if not text or text.startswith(("#", "//")):
            continue
        mark = _MARKS.search(text)
        if mark:
            end = "*/" if mark[0] == "/*" else mark[0]
            if end not in text[mark.end():]:
                closing = end
            yield None
            continue
        # Reject declarations, bare identifiers, literals and long embedded data.
        # Short executable lines end a match rather than hiding a changed statement.
        useful = text.split("//", 1)[0].split("#", 1)[0]
        size = len("".join(useful.split()))
        if (len(text) > 512 or size < 8 or _HEADER.match(text) or not _WORD.search(text)
                or text.startswith(("'", '"', "@")) or not any(c in useful for c in "()=:[]+-*/")):
            if text.strip("{}[]();,"):
                yield None
            continue
        column = len(raw) - len(raw.lstrip()) + 1
        yield number, column, size, blake2b(text.encode("utf-8"), digest_size=16).digest()


class Duplicates:
    """Index hashes of bounded windows, retaining no source text or syntax trees."""

    def __init__(self):
        self.remaining = MAX_REVIEW
        self.index = {}
        self.advice = {}
        self.limited = set()

    def add(self, filename: str, source: str):
        path = PurePosixPath(filename.replace("\\", "/").lower())
        if (path.suffix not in _CODE or _IGNORE.intersection(path.parts) or _ARTIFACT.search(path.name)
                or _GENERATED.search(source[:2048])):
            return
        if len(source) > min(MAX_SOURCE, self.remaining) or len(self.index) >= MAX_WINDOWS:
            self.limited.add(filename)
            return
        self.remaining -= len(source)
        window = deque()
        total = last_end = 0
        for line in _lines(source, path.suffix):
            if line is None:
                window.clear()
                total = 0
                continue
            window.append(line)
            total += line[2]
            # Each eligible line contributes at least eight characters. Keep the
            # shortest suffix meeting both thresholds, at most 38 entries.
            while len(window) > MIN_LINES and total - window[0][2] >= MIN_CHARS:
                total -= window.popleft()[2]
            if len(window) < MIN_LINES or total < MIN_CHARS or len({r[3] for r in window}) < 6:
                continue
            key = blake2b(b"".join(r[3] for r in window), digest_size=16).digest()
            start, column = window[0][:2]
            previous = self.index.get(key)
            if previous is None:
                if len(self.index) >= MAX_WINDOWS:
                    self.limited.add(filename)
                    return
                self.index[key] = (filename, start, column, line[0])
                continue
            origin, row, col, end = previous
            if origin == filename and end >= start:
                continue
            # Overlapping windows on a long repeated block make a single suggestion.
            overlap = start <= last_end
            last_end = line[0]
            if overlap:
                continue
            notes = self.advice.setdefault(filename, [])
            if len(notes) >= MAX_PER_FILE:
                self.limited.add(filename)
                return
            notes.append(dict(
                rule="DUP001", name="duplicate-code", line=start, column=column,
                problem=f"At least {len(window)} lines of code repeat another block in this review.",
                fix="Compare the two blocks. If they should change together, extract a shared function.",
                reference=None, original=dict(file=origin, line=row, column=col)))

    def finish(self, reports: list[dict]):
        """Keep suggestions separate from the automated pass or fail decision."""
        for report in reports:
            filename = report["file"]
            if filename in self.advice:
                report.setdefault("advice", []).extend(self.advice[filename])
            if filename in self.limited:
                report["duplicates_limited"] = True
