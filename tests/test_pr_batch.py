# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Verify the optional bulk reader with fixed Git blob IDs and no network."""
from contextlib import redirect_stderr, redirect_stdout
import http.client
import io
import json
import os
import secrets
import unittest
from unittest.mock import patch

from scorer import pr_batch as batch

EMPTY = "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391"
HELLO = "ce013625030ba8dba906f756967f9e9ca394464a"
UNICODE = "8a325c526f6416e960981613b686897fc85b58a1"
BINARY = "20b5be91886d0b6f26dc98a225c0dac05fe2c86e"


def blob(oid=HELLO, text="hello\n"):
    return dict(oid=oid, text=text, byteSize=len(text.encode()), isBinary=False, isTruncated=False)


class Batch(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, GITHUB_REPOSITORY="owner/demo.test", GH_TOKEN=secrets.token_urlsafe())
        env.start()
        self.addCleanup(env.stop)
        https = patch("http.client.HTTPSConnection")
        self.connect = https.start()
        self.addCleanup(https.stop)
        self.conn = self.connect.return_value
        self.reply = self.conn.getresponse.return_value
        self.reply.status = 200

    def respond(self, repository):
        self.reply.read.return_value = json.dumps({"data": {"repository": repository},
                                                   "errors": [{"message": "private details"}]}).encode()

    def test_partial_response_preserves_exact_utf8_crlf_and_empty_bytes(self):
        self.respond({"b0": blob(UNICODE, "é🍎\r\n"), "b1": None, "b2": blob(EMPTY, ""),
                      "b3": blob()})
        self.assertEqual(batch.read_texts([UNICODE, HELLO, EMPTY]), {UNICODE: "é🍎\r\n".encode(), EMPTY: b""})
        self.connect.assert_called_once_with("api.github.com", timeout=20)
        method, path, body, headers = self.conn.request.call_args.args
        self.assertEqual((method, path), ("POST", "/graphql"))
        self.assertEqual(headers["Authorization"], "Bearer " + os.environ["GH_TOKEN"])
        self.assertNotIn(os.environ["GH_TOKEN"], body)
        result = json.loads(body)
        self.assertEqual(result["variables"], {"owner": "owner", "name": "demo.test"})
        for i, oid in enumerate((UNICODE, HELLO, EMPTY)):
            self.assertIn(f'b{i}: object(oid: "{oid}")', result["query"])
        self.reply.read.assert_called_once_with(8 * 1024 * 1024 + 1)
        self.conn.close.assert_called_once_with()

    def test_reject_inconsistent_or_unverifiable_blobs_individually(self):
        for bad in (None, {}, dict(blob(), oid=EMPTY), dict(blob(), byteSize=True),
                    dict(blob(), byteSize=-1), dict(blob(), byteSize=7), dict(blob(), byteSize=5),
                    dict(blob(), byteSize=2 * 1024 * 1024 + 1), dict(blob(), isBinary=True),
                    dict(blob(), isBinary=None), dict(blob(), isTruncated=True), dict(blob(), isTruncated=0),
                    dict(blob(), text=None), dict(blob(), text="\ud800"), dict(blob(), text="jello\n")):
            with self.subTest(bad=bad):
                self.respond({"b0": bad, "b1": blob(EMPTY, "")})
                self.assertEqual(batch.read_texts([HELLO, EMPTY]), {EMPTY: b""})
        self.respond({"b0": blob(BINARY, "a\0b")})
        self.assertEqual(batch.read_texts([BINARY]), {})

    def test_invalid_input_never_opens_a_connection(self):
        for shas in (None, HELLO, [], [HELLO, HELLO], [None], [[]], [HELLO.upper()],
                     [HELLO[:-1]], [HELLO + "\n"], [f"{i:040x}" for i in range(21)]):
            self.assertEqual(batch.read_texts(shas), {})
        for repo in ("", "owner/..", "../name", "owner/path/more", "owner/name\n"):
            with patch.dict(os.environ, GITHUB_REPOSITORY=repo):
                self.assertEqual(batch.read_texts([HELLO]), {})
        for value in ("", "a\r\nb"):
            with patch.dict(os.environ, GH_TOKEN=value):
                self.assertEqual(batch.read_texts([HELLO]), {})
        self.connect.assert_not_called()

    def test_no_redirect_followed_or_error_body_read(self):
        for status in (206, 301, 403, 502):
            self.reply.status = status
            self.assertEqual(batch.read_texts([HELLO]), {})
        self.assertEqual(self.conn.request.call_count, 4)
        self.reply.read.assert_not_called()
        self.assertEqual(self.conn.close.call_count, 4)

    def test_failed_or_malformed_responses_are_silent(self):
        failures = [TimeoutError("private"), http.client.IncompleteRead(b"private"),
                    b"private", b"[]", b'{"data":null}', b'{"data":{"repository":[]}}',
                    b"[" * 5000, b" " * (batch.MAX_BYTES + 1)]
        output = io.StringIO()
        with redirect_stdout(output), redirect_stderr(output):
            self.reply.read.side_effect = failures
            for _ in failures:
                self.assertEqual(batch.read_texts([HELLO]), {})
        self.assertEqual(output.getvalue(), "")
        self.assertEqual(self.conn.close.call_count, len(failures))

    def test_maximum_batch_uses_one_request(self):
        shas = [f"{i:040x}" for i in range(19)] + [HELLO]
        self.respond({"b19": blob()})
        self.assertEqual(batch.read_texts(shas), {HELLO: b"hello\n"})
        self.conn.request.assert_called_once()
