# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Use fake connections for every request, including literal loopback addresses."""
import http.client
import json
import unittest
from unittest.mock import patch

from scorer import ai_transport as transport

URL = "https://private.example:8443/team-a/v1/chat/completions"
BODY = b'{"source":"private snippet"}'
TOKEN = "sample-" + "credential"
CHOICE = {"finish_reason": "stop", "message": {"role": "assistant", "content": "check this"}}


def response(choice=CHOICE):
    return json.dumps({"choices": [choice]}).encode()


class Transport(unittest.TestCase):
    def setUp(self):
        secure = patch("http.client.HTTPSConnection")
        local = patch("http.client.HTTPConnection")
        self.https, self.http = secure.start(), local.start()
        self.addCleanup(secure.stop)
        self.addCleanup(local.stop)
        self.connection = self.https.return_value
        self.reply = self.connection.getresponse.return_value
        self.http.return_value.getresponse.return_value = self.reply
        self.reply.status = 200
        self.headers = {}
        self.reply.getheader.side_effect = self.headers.get
        self.reply.read.return_value = response()

    def rejected(self, url=URL, body=BODY, key=TOKEN):
        with self.assertRaises(ValueError) as raised:
            transport.request(url, body, key)
        error = raised.exception
        self.assertIsNone(error.__context__)
        self.assertIsNone(error.__cause__)
        for secret in (TOKEN, "private", "snippet", "check this"):
            self.assertNotIn(secret, str(error))
        return str(error)

    def test_explicit_origin_path_and_headers(self):
        self.headers["Content-Length"] = str(len(response()))
        self.assertEqual(transport.request(URL, BODY, TOKEN), "check this")
        self.https.assert_called_once_with("private.example", 8443, timeout=30)
        self.connection.request.assert_called_once_with(
            "POST", "/team-a/v1/chat/completions", BODY,
            {"Authorization": "Bearer " + TOKEN, "Content-Type": "application/json", "Accept": "application/json"})
        self.reply.read.assert_called_once_with(transport.MAX_RESPONSE + 1)
        self.connection.close.assert_called_once_with()
        self.http.assert_not_called()

    def test_default_and_chunked_response(self):
        self.headers["Transfer-Encoding"] = "Chunked"
        self.assertEqual(transport.request(transport.DEFAULT_ENDPOINT, BODY, TOKEN), "check this")
        self.https.assert_called_once_with("api.openai.com", 443, timeout=transport.TIMEOUT)
        self.assertEqual(self.connection.request.call_args.args[1], "/v1/chat/completions")

    def test_local_http_requires_literal_loopback_and_a_port(self):
        for address, expected in (("127.0.0.1", "127.0.0.1"), ("[::1]", "::1")):
            url = f"http://{address}:11434/v1/chat/completions"
            self.assertEqual(transport.request(url, BODY, ""), "check this")
            # A local CPU model can take minutes. Remote providers keep the short limit.
            self.http.assert_called_once_with(expected, 11434, timeout=transport.LOCAL_TIMEOUT)
            self.assertGreater(transport.LOCAL_TIMEOUT, transport.TIMEOUT)
            self.assertNotIn("Authorization", self.http.return_value.request.call_args.args[3])
            self.http.return_value.close.assert_called_once_with()
            self.http.reset_mock()
        self.assertEqual(transport.request(url, BODY, TOKEN), "check this")
        self.assertEqual(self.http.return_value.request.call_args.args[3]["Authorization"], "Bearer " + TOKEN)
        self.rejected(url=url, key="two words")
        self.https.assert_not_called()

    def test_endpoint_validation_precedes_any_connection(self):
        for origin in ("HTTPS://localhost", "https://example.com:1", "https://192.0.2.1:65535",
                       "https://[2001:db8::1]", "http://127.0.0.1:8080", "http://[::1]:8080"):
            transport.validate_endpoint(origin + "/chat/completions")
        invalid = [None, "", " " + URL, URL + "\n", URL + "?", URL + "#", URL + "/", URL + "?key=private",
                   URL + "#private", URL.replace("team-a", "%2F"), URL.replace("team-a", "."),
                   URL.replace("team-a", ".."), URL.replace("team-a", ""), URL.replace("chat", "messages"),
                   URL.replace("team-a", "x" * 2048), URL.replace("https", "ftp")]
        for host in ("", "user@private", "user:private@example.com", "-bad", "bad-", "a..b", "abc:",
                     "x:0", "x:65536", "x:+1", "x:01:2", "x:other", "x\t.example", "x\\private",
                     "é.example", "[::12345]", "[127.0.0.1]", "127.1", "300.1.1.1", "a" * 64):
            invalid.append("https://" + host + "/chat/completions")
        for host in ("127.0.0.1", "[::1]", "127.0.0.1:0", "localhost:80", "[::2]:80", "private:80",
                     "127.0.0.1.example:80", "127.1:80", "127.0.0.2:80", "[::ffff:127.0.0.1]:80"):
            invalid.append("http://" + host + "/chat/completions")
        for url in invalid:
            with self.subTest(url=url), self.assertRaises(ValueError):
                transport.validate_endpoint(url)
            self.rejected(url=url)
        self.https.assert_not_called()
        self.http.assert_not_called()

    def test_invalid_key_or_body_never_starts_a_request(self):
        for key in ("", None, b"private", "private:secret", "private\r\n", "a" * 4097, "a=b", "π"):
            self.rejected(key=key)
        self.rejected(url="https://127.0.0.1/chat/completions", key="")
        for body in ("private snippet", b"", None):
            self.rejected(body=body)
        self.https.assert_not_called()
        self.http.assert_not_called()

    def test_http_errors_never_read_bodies_or_retry(self):
        for status in (201, 206, 301, 302, 307, 308, 401, 403, 429, 500, 503):
            self.reply.status = status
            message = self.rejected()
            if status in (401, 403):
                self.assertIn("API key", message)
            if status == 429:
                self.assertIn("rate limit", message)
            self.https.assert_called_once()
            self.connection.request.assert_called_once()
            self.connection.close.assert_called_once()
            self.reply.read.assert_not_called()
            self.https.reset_mock()
        self.http.assert_not_called()

    def test_protocol_errors_drop_provider_text_and_close_the_connection(self):
        for exc in (OSError("private"), TimeoutError(TOKEN), http.client.BadStatusLine("private"),
                    http.client.IncompleteRead(BODY), ValueError(TOKEN)):
            self.connection.getresponse.side_effect = exc
            self.rejected()
            self.connection.request.assert_called_once()
            self.connection.close.assert_called_once()
            self.connection.reset_mock()

    def test_partial_or_ambiguous_responses(self):
        for headers in ({"Content-Range": "bytes 0-1/4"}, {"Content-Length": "1, 1"},
                        {"Content-Length": str(transport.MAX_RESPONSE + 1)}, {"Transfer-Encoding": "gzip"},
                        {"Transfer-Encoding": "chunked", "Content-Length": "3"}):
            self.headers.clear()
            self.headers.update(headers)
            self.rejected()
            self.reply.read.assert_not_called()
        self.headers.clear()
        self.headers["Content-Length"] = str(len(response()) + 1)
        self.rejected()
        self.headers.clear()
        self.reply.read.return_value = response().ljust(transport.MAX_RESPONSE, b" ")
        self.assertEqual(transport.request(URL, BODY, TOKEN), "check this")
        self.reply.read.return_value += b" "
        self.rejected()

    def test_invalid_envelopes_and_duplicate_fields(self):
        data = response()
        for payload in (b"private", b"\xff", b"[]", b"[" * 2000, b"{}", b'{"choices":[]}',
                        b'{"choices":{}}', b'{"choices":[null]}', data[:-1] + b',"error":"private"}',
                        data[:-1] + b',"usage":NaN}', data[:-1] + b',"usage":Infinity}',
                        data.replace(b'"choices":', b'"choices":[],"choices":'),
                        data.replace(b'"content":', b'"content":"private","content":'),
                        response({"finish_reason": "length"}), response({"finish_reason": "stop"}),
                        json.dumps({"choices": [CHOICE, CHOICE]}).encode()):
            self.reply.read.return_value = payload
            self.rejected()

    def test_rejects_non_text_results_and_credential_echoes(self):
        for update in ({"role": "user"}, {"tool_calls": [{}]}, {"function_call": {}}, {"refusal": "private"},
                       {"content": []}, {"content": None}, {"content": " \n"}, {"content": "\ud800"},
                       {"content": "echo " + TOKEN}):
            self.reply.read.return_value = response(dict(CHOICE, message={**CHOICE["message"], **update}))
            self.rejected()
        self.reply.read.return_value = response().replace(b"check this", b"sample\\u002dcredential")
        self.rejected()
