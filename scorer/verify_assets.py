# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Check common asset containers without decoding images or rendering documents."""
import re
import zlib

_SUFFIXES = {".png": "PNG", ".jpg": "JPEG", ".jpeg": "JPEG", ".gif": "GIF", ".webp": "WebP", ".pdf": "PDF"}
_SIGNATURES = {b"\x89PNG\r\n\x1a\n": "PNG", b"\xff\xd8\xff": "JPEG", b"GIF87a": "GIF",
               b"GIF89a": "GIF", b"%PDF-": "PDF"}


def _png(data):
    # Each chunk has a length, type, payload and CRC. No decompression is needed.
    pos, pixels = 8, False
    while pos + 12 <= len(data):
        size = int.from_bytes(data[pos:pos + 4], "big")
        kind = data[pos + 4:pos + 8]
        end = pos + 8 + size
        if end + 4 > len(data) or zlib.crc32(data[pos + 4:end]) != int.from_bytes(data[end:end + 4], "big"):
            return False
        if pos == 8 or kind == b"IHDR":
            if pos != 8 or kind != b"IHDR" or size != 13 or b"\0" * 4 in (data[16:20], data[20:24]):
                return False
        elif kind == b"IDAT" and size:
            pixels = True
        elif kind == b"IEND":
            return pixels and size == 0 and end + 4 == len(data)
        pos = end + 4
    return False


def _jpeg(data):
    # Skip metadata by its declared size. A scan needs a frame and a final end marker.
    pos, frame = 2, False
    while pos + 4 <= len(data) and data[pos] == 0xff:
        marker = data[pos + 1]
        if marker == 0xff:  # Optional fill byte
            pos += 1
            continue
        size = int.from_bytes(data[pos + 2:pos + 4], "big")
        end = pos + 2 + size
        if size < 2 or end >= len(data) - 2:
            return False
        if 0xc0 <= marker <= 0xcf and marker not in (0xc4, 0xc8, 0xcc):
            frame = size >= 11 and b"\0\0" not in (data[pos + 5:pos + 7], data[pos + 7:pos + 9])
        if marker == 0xda:
            return frame and size >= 8 and data.endswith(b"\xff\xd9")
        pos = end
    return False


def _palette(flags):
    return 6 << (flags & 7) if flags & 0x80 else 0


def _gif(data):
    if len(data) < 14 or b"\0\0" in (data[6:8], data[8:10]):
        return False
    pos, image = 13 + _palette(data[10]), False
    while pos < len(data):
        if data[pos] == 0x3b:
            return image and pos + 1 == len(data)
        if data[pos] == 0x21:  # Extension and label
            pos += 2
        elif data[pos] == 0x2c and pos + 10 <= len(data):
            pos += 11 + _palette(data[pos + 9])  # Image descriptor, palette and LZW code size
            if pos >= len(data) or not data[pos]:
                return False
            image = True
        else:
            return False
        while pos < len(data) and data[pos]:
            pos += 1 + data[pos]
        pos += 1  # Zero-length sub-block
    return False


def _webp(data):
    if int.from_bytes(data[4:8], "little") + 8 != len(data):
        return False
    pos, image = 12, False
    while pos + 8 <= len(data):
        kind = data[pos:pos + 4]
        size = int.from_bytes(data[pos + 4:pos + 8], "little")
        start = pos + 8
        pos = start + size + (size & 1)  # RIFF chunks have even lengths after padding.
        if kind == b"VP8 ":
            image = size > 10 and data[start + 3:start + 6] == b"\x9d\x01\x2a"
        elif kind == b"VP8L":
            image = size > 5 and data[start:start + 1] == b"/"
        elif kind == b"ANMF":
            # A frame starts with a 16-byte header, then alpha or image data.
            image = size > 24 and data[start + 16:start + 20] in (b"ALPH", b"VP8 ", b"VP8L")
        elif kind == b"VP8X" and size != 10:
            return False
    return image and pos == len(data)


def _pdf(data):
    if not re.match(rb"%PDF-(?:1\.[0-7]|2\.0)[\r\n]", data):
        return False
    # The final revision points to either a classic cross-reference table or a stream object.
    contents, _, tail = data.rpartition(b"startxref")
    match = re.fullmatch(rb"\s+([0-9]{1,20})\s+%%EOF\s*", tail)
    if not match:
        return False
    table = contents[int(match[1]):]
    if table.startswith(b"xref"):
        return bool(re.match(rb"xref\s+[0-9]+\s+[0-9]+\s", table) and b"trailer" in table)
    return bool(re.match(rb"[0-9]+\s+[0-9]+\s+obj\s", table) and b"/XRef" in table and b"endobj" in table)


_CHECKS = {"PNG": _png, "JPEG": _jpeg, "GIF": _gif, "WebP": _webp, "PDF": _pdf}


def _issue(rule, problem, fix):
    return dict(rule=rule, name=rule, line=1, column=1, problem=problem, fix=fix, reference=None)


def inspect_asset(data: bytes, suffix: str):
    """Return a format and file-level findings, or None for an unrecognized asset."""
    expected = _SUFFIXES.get(suffix.lower())
    actual = next((name for signature, name in _SIGNATURES.items() if data.startswith(signature)), None)
    if data.startswith(b"RIFF") and data[8:12] == b"WEBP":
        actual = "WebP"
    kind = actual or expected
    if not kind:
        return None
    issues = []
    if actual and suffix and actual != expected:
        issues.append(_issue("asset-extension-mismatch", f"The file header identifies {actual} data.",
                             "Use the matching extension or export the intended format."))
    if not actual or not _CHECKS[actual](data):
        issues.append(_issue("asset-structure", f"The {kind} structure is incomplete or inconsistent.",
                             "Compare with the original file and export a fresh copy."))
    return f"{kind} structure", issues
