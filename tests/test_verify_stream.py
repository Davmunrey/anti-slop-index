# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Verify complete byte accounting, bounded streaming and partial-review reports."""
from hashlib import sha256
from io import BytesIO
import json
import unittest
from unittest.mock import Mock, patch

from scorer import verify_stream as stream


class StreamReview(unittest.TestCase):
    def complete(self, data, chunk=stream.CHUNK_SIZE):
        source = BytesIO(data)

        def read(n):
            self.assertTrue(0 < n <= 65536)
            return source.read(min(chunk, n))

        result = stream.review_stream("file.txt", Mock(read=read), len(data))
        self.assertTrue(result["read_complete"])
        self.assertEqual(result["status"], "incomplete")
        self.assertEqual(result["level"], "partial")
        self.assertIn("syntax", result["reason"])
        self.assertEqual(result["bytes_read"], len(data))
        self.assertEqual(result["sha256"], sha256(data).hexdigest())
        return result

    def test_scans_past_two_mib_without_treating_a_chunk_as_a_line(self):
        data = (b"x" * (33 * 65536) + b"<<<<<<< inline\n" + b"\n" * 65518
                + b"<<<<<<< private_name\n" + b"x" * 200000 + b"\n>>>>>>> other")
        report = self.complete(data)
        self.assertEqual([x["line"] for x in report["findings"]], [65520, 65522])
        self.assertIn("2 MiB", report["reason"])
        self.assertNotIn("private_name", json.dumps(report))

    def test_short_reads_bom_mixed_newlines_and_marker_at_eof(self):
        data = ("\ufeff<<<<<<< secret\r\n🍎\r||||||| base\n=======\n>>>>>>>").encode()
        for size in (1, 2, 7, 8, 9, 64):
            with self.subTest(chunk=size):
                findings = self.complete(data, size)["findings"]
                self.assertEqual([f["line"] for f in findings], [1, 3, 4, 5])
                for issue in findings:
                    self.assertEqual(issue["rule"], "merge-conflict")
                    self.assertEqual(issue["column"], 1)
                    self.assertIsNone(issue["reference"])
                    self.assertTrue(issue["fix"] and issue["problem"])
                self.assertNotIn("secret", json.dumps(findings))

    def test_only_exact_markers_at_the_start_of_a_line(self):
        for text in (b"", b"Heading\n=======\n", b" <<<<<<< branch\ntext >>>>>>>\n", b"<<<<<<<word\n========\n>>>>>>"):
            self.assertEqual(self.complete(text, 1)["findings"], [])

    def test_late_binary_or_invalid_utf8_cancels_tentative_text_matches(self):
        for suffix in (b"\0more", b"\xff", b"\xe2\x82"):
            report = self.complete(b"<<<<<<< ignored\n" + suffix, 1)
            self.assertEqual(report["findings"], [])
            self.assertIn("Binary", report["reason"])
        self.assertIn("Binary", self.complete(b"\xef\xbb")["reason"])

    def test_marker_flood_is_counted_but_the_report_is_bounded(self):
        report = self.complete(b"<<<<<<< branch\n" * 5000)
        self.assertEqual(len(report["findings"]), stream.MAX_FINDINGS)
        self.assertIn("of 5000", report["reason"])

    def test_short_long_and_interrupted_reads_never_claim_a_complete_digest(self):
        data = b"<<<<<<< secret\n"
        for size in (len(data) - 1, len(data) + 1):
            report = stream.review_stream("file.txt", BytesIO(data), size)
            self.assertFalse(report["read_complete"])
            self.assertEqual(report["bytes_read"], len(data))
            self.assertIsNone(report["sha256"])
            self.assertIn("expected size", report["reason"])
        for error in (OSError("secret"), None):
            source = Mock()
            source.read.side_effect = [data, error]
            report = stream.review_stream("file.txt", source)
            self.assertEqual(report["bytes_read"], len(data))
            self.assertFalse(report["read_complete"])
            self.assertEqual(report["findings"], [])
            self.assertIsNone(report["sha256"])
            self.assertNotIn("secret", json.dumps(report))

    def test_known_oversize_is_rejected_and_unknown_size_has_one_byte_probe(self):
        with patch.object(stream, "MAX_BYTES", 8):
            self.complete(b"12345678")
            source = BytesIO(b"0123456789")
            known = stream.review_stream("x", source, 10)
            self.assertEqual(source.tell(), 0)
            self.assertIn("limit", known["reason"])
            unknown = stream.review_stream("x", source)
            self.assertEqual(unknown["bytes_read"], 9)
            self.assertFalse(unknown["read_complete"])
            self.assertIsNone(unknown["sha256"])
            self.assertFalse(source.closed)
