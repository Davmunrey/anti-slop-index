# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Read large files in bounded chunks. A complete read is still a partial review."""
import codecs
import hashlib
from http.client import HTTPException
import io
import re

MAX_BYTES = 100 * 1024 * 1024
CHUNK_SIZE = 64 * 1024
MAX_FINDINGS = 100
# A newline plus seven marks can straddle two chunks. Wait for a delimiter
# before reporting a match, so a long underline or an inline example is safe.
_MARKER = re.compile(r"\n(?:<{7}|>{7}|\|{7}|={7})(?=[ \t\n])")


def _conflict(line):
    return dict(rule="merge-conflict", name="merge-conflict", line=line, column=1,
                problem="This line starts with a merge conflict marker.",
                fix="Resolve the conflicting edits and remove the markers.", reference=None)


def review_stream(filename, stream, expected_size=None):
    """Read an open binary stream without closing it. Only hash complete files."""
    digest = hashlib.sha256()
    decoder = io.IncrementalNewlineDecoder(codecs.getincrementaldecoder("utf-8")(), True)
    first = True
    in_conflict = False
    read = lines = hits = 0
    findings = []
    tail = "\n"  # Treat the start of the first line like every other line.
    result = dict(file=filename, tool="Stream review", status="incomplete", level="partial",
                  read_complete=False, sha256=None, findings=[])

    def interrupted(reason):
        return dict(result, bytes_read=read, reason=reason + " Full syntax checks did not run.",
                    next_step="Check the file size and read permissions, then retry locally.")

    if expected_size is not None and expected_size > MAX_BYTES:
        return interrupted("File exceeds the 100 MiB stream limit.")

    while True:
        try:
            # At the limit one extra byte distinguishes an exact fit from overflow.
            chunk = stream.read(min(CHUNK_SIZE, MAX_BYTES - read + 1))
            if not isinstance(chunk, (bytes, bytearray)):
                raise OSError
        except (OSError, ValueError, HTTPException):
            return interrupted("File read interrupted.")
        read += len(chunk)
        if read > MAX_BYTES:
            return interrupted("File exceeds the 100 MiB stream limit.")
        digest.update(chunk)
        if decoder is not None:
            try:
                text = decoder.decode(chunk, final=not chunk)
                if "\0" in text:
                    raise ValueError
            except ValueError:
                # A late NUL or decoding error invalidates all earlier text matches.
                decoder = None
                if not chunk:
                    break
                continue
            if first and text:
                text = text.removeprefix("\ufeff")
                first = False
            block = tail + text + ("" if chunk else "\n")
            pos = 0
            line = lines
            for match in _MARKER.finditer(block):
                mark = block[match.start() + 1]
                # A standalone separator can be an ordinary Markdown heading.
                if mark in "=|" and not in_conflict:
                    continue
                in_conflict = mark != ">"
                hits += 1
                if hits <= MAX_FINDINGS:
                    line += block.count("\n", pos, match.start() + 1)
                    pos = match.start() + 1
                    findings.append(_conflict(line))
            tail = block[-8:]
            lines += block.count("\n") - tail.count("\n")
        if not chunk:
            break

    if expected_size is not None and read != expected_size:
        return interrupted("File read interrupted. Byte count differs from the expected size.")

    result.update(read_complete=True, bytes_read=read, sha256=digest.hexdigest())
    reason = "File exceeds 2 MiB. " if read > 2 * 1024 * 1024 else ""
    if decoder is None:
        reason += "Read every byte. Binary or non-UTF-8 data prevented text checks. Full syntax checks did not run."
        return dict(result, reason=reason, next_step="Check the file with its native format validator.")
    reason += "Read the whole UTF-8 file and checked for merge markers. Full syntax checks did not run."
    if hits > MAX_FINDINGS:
        reason += f" Showing the first {MAX_FINDINGS} of {hits} markers."
    return dict(result, findings=findings, reason=reason,
                next_step="Run the native checker locally for a full syntax review.")
