# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Exercise container checks on project artwork and small, local format fixtures."""
import base64
from pathlib import Path
import unittest
import zlib

from scorer.verify_assets import inspect_asset

ASSETS = Path(__file__).resolve().parents[1] / "assets"
PNG = (ASSETS / "social-preview.png").read_bytes()
JPEG = (ASSETS / "collection.jpg").read_bytes()
GIF = base64.b64decode("R0lGODlhAQABAIAAAAAAAP///ywAAAAAAQABAAACAUwAOw==")
WEBP = base64.b64decode("UklGRiIAAABXRUJQVlA4IBYAAAAwAQCdASoBAAEADsD+JaQAA3AAAAAA")
LOSSLESS = base64.b64decode("UklGRhoAAABXRUJQVlA4TA0AAAAvAAAAEAcQERGIiP4HAA==")


def _pdf():
    body = b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n"
    pages = len(body)
    body += b"2 0 obj\n<< /Type /Pages /Kids [] /Count 0 >>\nendobj\n"
    xref = (b"xref\n0 3\n0000000000 65535 f \n0000000009 00000 n \n%010d 00000 n \n" % pages)
    return body + xref + b"trailer\n<< /Size 3 /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % len(body)


def _riff(chunks):
    return b"RIFF" + (len(chunks) + 4).to_bytes(4, "little") + b"WEBP" + chunks


FORMATS = [(PNG, ".png", "PNG"), (JPEG, ".jpg", "JPEG"), (GIF, ".gif", "GIF"),
           (WEBP, ".webp", "WebP"), (_pdf(), ".pdf", "PDF")]


class VerifyAssets(unittest.TestCase):
    def assert_damaged(self, data, suffix):
        _, issues = inspect_asset(data, suffix)
        self.assertIn("asset-structure", [issue["rule"] for issue in issues])

    def test_extensions_are_optional_and_case_insensitive(self):
        for data, suffix, name in FORMATS:
            for extension in (suffix.upper(), ""):
                with self.subTest(format=name, extension=extension):
                    self.assertEqual(inspect_asset(data, extension), (name + " structure", []))
        self.assertEqual(inspect_asset(JPEG, ".jpeg"), ("JPEG structure", []))
        self.assertEqual(inspect_asset(LOSSLESS, ".webp"), ("WebP structure", []))

    def test_missing_header_empty_asset_and_lost_trailer_are_findings(self):
        for data, suffix, name in FORMATS:
            with self.subTest(format=name):
                self.assert_damaged(b"", suffix)
                self.assert_damaged(data[1:], suffix)
                self.assert_damaged(data[:10], suffix)
                self.assert_damaged(data[:-3], suffix)

    def test_mismatch_and_findings_do_not_quote_content_or_the_suffix(self):
        for extension in (".pdf", ".private"):
            name, issues = inspect_asset(PNG, extension)
            self.assertEqual(name, "PNG structure")
            self.assertEqual([item["rule"] for item in issues], ["asset-extension-mismatch"])
        _, issues = inspect_asset(b"%PDF-1.7\nprivate excerpt", ".private")
        self.assertEqual(len(issues), 2)
        self.assertNotIn("private", str(issues))
        for item in issues:
            self.assertEqual((item["line"], item["column"], item["reference"]), (1, 1, None))
            self.assertTrue(item["problem"] and item["fix"] and item["name"])

    def test_unknown_text_and_other_riff_types_fall_through(self):
        for data, suffix in [(b"", ""), (b"review", ".md"), (b"RIFF\x04\0\0\0WAVE", ".wav"),
                             (b"\x00\x01", ".bin")]:
            self.assertIsNone(inspect_asset(data, suffix))

    def test_png_requires_intact_chunks_with_image_data(self):
        self.assert_damaged(PNG[:60] + bytes([PNG[60] ^ 1]) + PNG[61:], ".png")
        self.assert_damaged(PNG[:33] + PNG[-12:], ".png")
        self.assert_damaged(PNG[:8] + PNG[-12:], ".png")
        self.assert_damaged(PNG + b"extra", ".png")
        self.assert_damaged(PNG[:33] + PNG[8:], ".png")
        text = b"tEXtTitle\0chart"
        chunk = (len(text) - 4).to_bytes(4, "big") + text + zlib.crc32(text).to_bytes(4, "big")
        self.assertEqual(inspect_asset(PNG[:33] + chunk + PNG[33:], ".png"), ("PNG structure", []))

    def test_jpeg_checks_frame_and_scan_after_skipping_metadata(self):
        self.assertEqual(inspect_asset(JPEG[:2] + b"\xff" + JPEG[2:], ".jpg"), ("JPEG structure", []))
        self.assert_damaged(b"\xff\xd8\xff\xe0\x00\x01invalid\xff\xd9", ".jpg")
        self.assert_damaged(b"\xff\xd8\xff\xe0\x00\x02invalid\xff\xd9", ".jpg")
        self.assert_damaged(b"\xff\xd8\xff\xda\x00\x08" + b"0" * 10 + b"\xff\xd9", ".jpg")

    def test_gif_checks_screen_and_subblock_lengths(self):
        comment = b"!\xfe\x03abc\x00"
        self.assertEqual(inspect_asset(GIF[:19] + comment + GIF[19:], ".gif"), ("GIF structure", []))
        self.assert_damaged(GIF[:6] + b"\0\0" + GIF[8:], ".gif")
        self.assert_damaged(GIF[:19] + b";", ".gif")
        self.assert_damaged(GIF[:19] + b"?", ".gif")
        self.assert_damaged(GIF[:30] + b"\0;", ".gif")
        self.assert_damaged(GIF[:30] + b"\xff;", ".gif")

    def test_webp_checks_chunk_bounds_and_padding_in_addition_to_file_length(self):
        extended = b"VP8X\x0a\0\0\0" + bytes(10) + LOSSLESS[12:]
        self.assertEqual(inspect_asset(_riff(extended), ".webp"), ("WebP structure", []))
        self.assert_damaged(_riff(LOSSLESS[12:-1]), ".webp")
        self.assert_damaged(_riff(b"VP8X\x02\0\0\0xx"), ".webp")
        self.assert_damaged(_riff(b"ANMF\x02\0\0\0xx"), ".webp")
        self.assert_damaged(_riff(WEBP[12:23] + b"bad" + WEBP[26:]), ".webp")

    def test_pdf_checks_the_final_cross_reference_offset(self):
        self.assert_damaged(_pdf().replace(b"1.4", b"4.5"), ".pdf")
        self.assert_damaged(_pdf().replace(b"trailer", b"missing"), ".pdf")
        self.assert_damaged(_pdf().split(b"startxref")[0] + b"startxref\n0\n%%EOF", ".pdf")
        self.assertEqual(inspect_asset(_pdf() + b"\r\n", ".pdf"), ("PDF structure", []))
