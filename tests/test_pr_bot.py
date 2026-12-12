# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Verify the read and publish boundaries without credentials or network calls."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, call

from scorer import pr_bot as bot

SHA = "abcde" * 8
BODY = bot.MARKER + "\n### Anti-Slop review"
INFO = {"state": "open", "head": {"sha": SHA}}
REAL = {"id": 123, "body": BODY, "user": {"login": "github-actions[bot]"}}
OTHER = dict(REAL, id=1, user={"login": "someone"})
COMMENTS = "issues/42/comments"


@patch.dict(os.environ, GITHUB_REPOSITORY="owner/demo", GH_TOKEN="test-only", PR_NUMBER="42")
class Bot(unittest.TestCase):
    @patch("http.client.HTTPSConnection")
    def test_api_does_not_redirect_or_log_responses(self, https):
        connection = https.return_value
        reply = connection.getresponse.return_value
        reply.status = 201
        reply.read.return_value = b'{"ok":true}'
        self.assertEqual(bot.request(COMMENTS, "POST", BODY), {"ok": True})
        https.assert_called_once_with("api.github.com", timeout=20)
        method, url, data, headers = connection.request.call_args.args
        self.assertEqual((method, url), ("POST", "/repos/owner/demo/" + COMMENTS))
        self.assertEqual(json.loads(data), {"body": BODY})
        self.assertEqual(headers["Authorization"], "Bearer test-only")
        for status, data, error in [(301, b"secret", OSError), (403, b"secret", OSError),
                                    (200, b"secret", ValueError), (200, b"x" * (bot.MAX_BYTES + 1), OverflowError)]:
            reply.status, reply.read.return_value = status, data
            with self.assertRaises(error) as failure:
                bot.request("pulls/42")
            self.assertNotIn("secret", str(failure.exception))
        self.assertEqual(connection.close.call_count, 5)
        with patch.dict(os.environ, GITHUB_REPOSITORY="../other/path"), self.assertRaises(ValueError):
            bot.request(COMMENTS)

    @patch("scorer.pr_bot.request")
    def test_create_ignores_forged_marker_and_other_bot_messages(self, api):
        api.side_effect = [[OTHER, dict(REAL, body=None)], INFO, {}]
        bot.publish(42, SHA, BODY)
        self.assertEqual(api.call_args_list, [call(COMMENTS + "?per_page=100&page=1"),
                                               call("pulls/42"), call(COMMENTS, "POST", BODY)])

    @patch("scorer.pr_bot.request")
    def test_update_one_comment_after_pagination(self, api):
        api.side_effect = [[OTHER] * 100, [REAL], INFO, {}]
        with patch.dict(os.environ, REVIEW=json.dumps({"sha": SHA, "body": BODY})):
            bot.main("publish")
        self.assertEqual(api.call_args_list[1], call(COMMENTS + "?per_page=100&page=2"))
        api.assert_called_with("issues/comments/123", "PATCH", BODY)

    @patch("scorer.pr_bot.request")
    def test_no_write_when_stale_ambiguous_closed_or_missing(self, api):
        for state in [dict(INFO, state="closed"), dict(INFO, head={"sha": "d" * 40})]:
            api.side_effect = [[], state]
            with self.assertRaisesRegex(ValueError, "stale"):
                bot.publish(42, SHA, BODY)
        api.side_effect = [[OTHER] * 100] * 10
        with self.assertRaisesRegex(ValueError, "duplicate"):
            bot.publish(42, SHA, BODY)
        for sha, content in [(SHA, ""), ("0", BODY)]:
            with self.assertRaises(ValueError):
                bot.publish(42, sha, content)
        for args in api.call_args_list:
            self.assertEqual(len(args.args), 1)

    @patch("scorer.pr_bot.scan")
    def test_scan_writes_one_json_line_and_cannot_publish(self, scan):
        scan.return_value = dict(sha=SHA, files=[], unsupported=1, removed=0, unscanned=0)
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / "output"
            with patch.dict(os.environ, GITHUB_OUTPUT=str(out)):
                bot.main("scan")
            line, = out.read_text(encoding="utf-8").splitlines()
            key, value = line.split("=", 1)
            self.assertEqual(key, "review")
            data = json.loads(value)
            self.assertEqual(data["sha"], SHA)
            self.assertTrue(data["body"].startswith(BODY))
            scan.assert_called_once_with(bot.request, 42)
        with self.assertRaises(ValueError):
            bot.main("unknown")
        with patch.dict(os.environ, PR_NUMBER="0"), self.assertRaises(ValueError):
            bot.main("publish")
