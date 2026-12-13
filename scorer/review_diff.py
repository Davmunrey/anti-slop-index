# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Make a bounded unified diff in memory, without repository filters or external programs."""
import difflib
import io

MAX_BLOB = 128 * 1024
MAX_LINES = 1024
MAX_PATCH = 32 * 1024


def _lines(text):
    if text is None:
        return []
    if (len(text) > MAX_BLOB or len(text.encode()) > MAX_BLOB or "\x00" in text
            or "\r" in text.replace("\r\n", "")):
        raise ValueError("Expected bounded text.")
    # Bound SequenceMatcher work even on short, highly repetitive lines.
    if text.count("\n") + int(not text.endswith("\n") and bool(text)) > MAX_LINES:
        raise ValueError("Too many lines for a local diff.")
    return list(io.StringIO(text))


def unified_patch(old, new, path: str) -> str:
    """Use None for an absent file. Keep CRLF and distinguish a missing final newline."""
    if not path or len(path) > 4096 or not path.isprintable():
        raise ValueError("Expected a printable path.")
    before = "/dev/null" if old is None else "a/" + path
    after = "/dev/null" if new is None else "b/" + path
    rows = difflib.unified_diff(_lines(old), _lines(new), before, after, n=3)
    patch = "".join(row if row.endswith("\n") else row + "\n\\ No newline at end of file\n" for row in rows)
    if not patch or len(patch.encode()) > MAX_PATCH:
        raise ValueError("Empty or oversized text diff.")
    return patch
