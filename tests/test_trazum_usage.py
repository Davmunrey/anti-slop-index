# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Verify local, opt-in Trazum accounting around the single confirmed request."""
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timedelta
import io
import json
import os
from pathlib import Path
import stat
import tempfile
import unittest
from unittest.mock import patch

from scorer import advise, ai_transport, trazum_usage

_KEY = "private-" + "credential"
_ARGS = ["--provider", "openrouter", "--model", "vendor/alias", "private.py"]
_LOG = ["--trazum-usage", "usage.jsonl"]
_USAGE = {"prompt_tokens": 40, "completion_tokens": 10, "total_tokens": 50}
_REVIEW = {"id": 1, "change": "Private advice.", "impact": "Different result.", "test": "Check the boundary."}
_REPLY = {"id": "private_id", "model": "private_model", "cost": 123.45,
          "choices": [{"finish_reason": "stop", "message": {"role": "assistant",
                       "content": json.dumps({"reviews": [_REVIEW]})}}], "usage": _USAGE}


class TrazumUsage(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(folder.name)
        env = patch.dict(os.environ, {"OPENROUTER_API_KEY": _KEY}, clear=True)
        env.start()
        self.addCleanup(env.stop)
        self.log = Path(_LOG[1])
        Path("private.py").write_text("private_source = 1")
        remote = patch.object(ai_transport, "_post", return_value=_REPLY)
        self.post = remote.start()
        self.addCleanup(remote.stop)
        self.preview = self.cli(_ARGS + ["--show-request"])
        self.send = _ARGS + ["--send", self.preview["preview_id"]]

    def cli(self, args, expected=0, warning=""):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = advise.main([*args, "--json"])
        self.assertEqual(code, expected, out.getvalue())
        self.assertNotIn(_KEY, out.getvalue() + err.getvalue())
        self.assertNotIn("private", err.getvalue())
        if warning:
            self.assertIn(warning, err.getvalue())
        else:
            self.assertEqual(err.getvalue(), "")
        return json.loads(out.getvalue())

    def rows(self):
        text = self.log.read_text()
        self.assertTrue(text.endswith("\n"))
        for secret in ("private", _KEY, self.preview["preview_id"], "cost", "openrouter", "http"):
            self.assertNotIn(secret, text.lower())
        return [json.loads(line) for line in text.splitlines()]

    def test_explicit_consent_and_preview_binding(self):
        for args in (_ARGS, _ARGS + ["--show-request"], ["--list-providers"]):
            self.assertIn("--send", self.cli(args + _LOG, 2)["error"])
        for args in (_ARGS + ["--send", "wrong"], self.send + ["--language", "es"]):
            self.assertIn("mismatch", self.cli(args + _LOG, 2)["error"])
        self.post.assert_not_called()
        self.assertFalse(self.log.exists())
        self.cli(self.send)
        self.assertFalse(self.log.exists())

    def test_append_private_jsonl_without_changing_request_or_advice(self):
        self.post.return_value = dict(_REPLY, usage=dict(_USAGE, private_id=123, cost=99, answer="private",
                                      prompt_tokens_details=dict(cached_tokens=4, cache_write_tokens=3, secret=_KEY)))
        for _ in range(2):
            review = self.cli(self.send + _LOG)
            self.assertEqual(review["reviews"][0]["change"], _REVIEW["change"])
            self.assertEqual(review["preview_id"], self.preview["preview_id"])
            self.assertEqual(json.loads(self.post.call_args.args[1]), self.preview["request"])
        self.assertEqual(self.post.call_count, 2)
        self.assertEqual(stat.S_IMODE(self.log.stat().st_mode), 0o600)
        rows = self.rows()
        self.assertEqual(len(rows), 2)
        for row in rows:
            self.assertEqual(datetime.fromisoformat(row.pop("timestamp")).utcoffset(), timedelta())
            self.assertEqual(row, {"model": "vendor/alias", "label": "anti-slop-advise", "interactive": True,
                                   "usage": {"prompt_tokens": 40, "completion_tokens": 10,
                                             "prompt_tokens_details": {"cached_tokens": 4, "cache_write_tokens": 3}}})

    def test_native_formats_preserve_provider_cache_semantics(self):
        for protocol, values in (
                ("responses", dict(input_tokens=32, output_tokens=8, input_tokens_details=dict(cached_tokens=30))),
                ("anthropic", dict(input_tokens=4, output_tokens=5, cache_read_input_tokens=20,
                                   cache_creation_input_tokens=7, cache_creation=dict(ephemeral_5m_input_tokens=3,
                                                                                     ephemeral_1h_input_tokens=4))),
                ("anthropic", dict(input_tokens=4, output_tokens=5)),
                ("gemini", dict(promptTokenCount=100, candidatesTokenCount=51, thoughtsTokenCount=12,
                                toolUsePromptTokenCount=16, cachedContentTokenCount=90))):
            field = "usageMetadata" if protocol == "gemini" else "usage"
            self.post.return_value = {field: dict(values, private_id=_KEY, cost=4)}
            # Even an unusable answer can be billable. Don't forward provider strings.
            with trazum_usage.writer(str(self.log.absolute()), "vendor/alias", protocol) as record:
                with self.assertRaises(ValueError):
                    ai_transport.request("private", b"x", _KEY, protocol, on_usage=record)
            row = self.rows()[-1]
            self.assertEqual(row[field], values)
            self.assertNotIn("usage" if protocol == "gemini" else "usageMetadata", row)
        self.assertEqual(self.post.call_count, 4)

    def test_invalid_advice_is_counted_once_but_unsuccessful_requests_are_not(self):
        partial = {"finish_reason": "length"}
        malformed = {"finish_reason": "stop", "message": {"role": "assistant", "content": "private text"}}
        for choice in (partial, malformed):
            self.post.return_value = dict(_REPLY, choices=[choice])
            self.cli(self.send + _LOG, 2)
        self.post.return_value = dict(_REPLY, error="private")
        self.cli(self.send + _LOG, 2)
        self.post.side_effect = ValueError("Request rejected.")
        self.cli(self.send + _LOG, 2)
        self.assertEqual(len(self.rows()), 2)
        self.assertEqual(self.post.call_count, 4)

    def test_missing_and_invalid_usage_preserve_results_without_fake_rows(self):
        for usage in (None, {}, "private", [], dict(total_tokens=5), dict(prompt_tokens=1),
                      dict(_USAGE, prompt_tokens=True), dict(_USAGE, completion_tokens=-1),
                      dict(_USAGE, total_tokens=51), dict(_USAGE, prompt_tokens=1.5),
                      dict(_USAGE, prompt_tokens=10**13), dict(_USAGE, prompt_tokens_details={"cached_tokens": 50}),
                      dict(prompt_tokens=0, completion_tokens=0, prompt_tokens_details=dict(cached_tokens=0))):
            self.post.return_value = dict(_REPLY, usage=usage)
            self.assertEqual(self.cli(self.send + _LOG, warning="No Trazum row")["status"], "unverified")
        self.assertEqual(self.log.stat().st_size, 0)
        for protocol, usage in (
                ("anthropic", dict(input_tokens=2, output_tokens=1, cache_creation_input_tokens=1,
                                   cache_creation=dict(ephemeral_5m_input_tokens=2))),
                ("gemini", dict(promptTokenCount=4, candidatesTokenCount=3, cachedContentTokenCount=7)),
                ("other", _USAGE)):
            with self.assertRaises(ValueError):
                trazum_usage._tokens(protocol, usage)

    def test_unknown_cache_details_are_not_copied(self):
        counts = dict(input_tokens=3, output_tokens=2)
        for protocol, detail in (("responses", "input_tokens_details"), ("anthropic", "cache_creation")):
            data = {**counts, detail: {"private": _KEY}}
            self.assertEqual(trazum_usage._tokens(protocol, data), counts)

    def test_invalid_files_fail_before_the_model_call(self):
        target = Path("private.jsonl")
        target.write_text("private\n")
        target.chmod(0o600)
        self.log.symlink_to(target)
        Path("linked").symlink_to(".", target_is_directory=True)
        for path in (str(self.log), "linked/private.jsonl", "private.py", "missing/usage.jsonl", "https://x/a.jsonl"):
            self.cli(self.send + [_LOG[0], path], 2)
        self.log.unlink()
        os.link(target, self.log)
        self.cli(self.send + _LOG, 2)
        self.log.unlink()
        os.mkfifo(self.log, 0o600)
        self.cli(self.send + _LOG, 2)
        self.log.unlink()
        self.log.write_text("private\n")
        self.log.chmod(0o640)
        self.cli(self.send + _LOG, 2)
        self.log.chmod(0o600)
        with patch.object(os, "geteuid", return_value=-1):
            self.cli(self.send + _LOG, 2)
        self.log.write_text("private")
        self.cli(self.send + _LOG, 2)
        self.post.assert_not_called()
        self.assertEqual(target.read_text(), "private\n")
        self.assertEqual(self.log.read_text(), "private")

    def test_log_failures_after_send_warn_without_retry_or_losing_reviews(self):
        for effect in (OSError("private"), lambda fd, data: 1):
            with patch.object(os, "write", side_effect=effect):
                result = self.cli(self.send + _LOG, warning="Do not repeat")
            self.assertEqual(result["status"], "unverified")
        self.assertEqual(self.post.call_count, 2)

        def changed(*args):
            self.log.chmod(0o644)
            return _REPLY

        self.post.side_effect = changed
        self.cli(self.send + _LOG, warning="Do not repeat")
        self.assertEqual(self.post.call_count, 3)
        self.assertEqual(self.log.stat().st_size, 0)

    def test_deferred_close_error_does_not_repeat_the_request(self):
        close = os.close

        def delayed_failure(fd):
            regular = stat.S_ISREG(os.fstat(fd).st_mode)
            close(fd)
            if regular:
                raise OSError("private")

        with patch.object(os, "close", side_effect=delayed_failure):
            self.cli(self.send + _LOG, warning="Do not repeat")
        self.post.assert_called_once()
        self.assertEqual(len(self.rows()), 1)
