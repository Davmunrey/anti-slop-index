# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Exercise consent, data selection, output boundaries and provider isolation."""
import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from scorer import advise, ai_providers, ai_transport, web

LOCAL = ["--provider", "ollama", "--model", "local:small", "cost.py"]
HOST = "https://private.example/v1/chat/completions"
CUSTOM = ["--provider", "custom", "--endpoint", HOST, "--model", "local:small", "cost.py"]
CLOUD = ["--provider", "openrouter", "--model", "vendor/model", "cost.py"]
VALUE = "mock-" + "credential-9274"
ROW = {"id": 1, "change": "Subtracts a discount.", "impact": "Checkout total falls.",
       "test": "Expect 850 cents on a 1000 cent order with 150 off."}
ANSWER = json.dumps({"reviews": [ROW]})


class Advice(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(folder.name)
        env = patch.dict(os.environ, {"OPENAI_API_KEY": VALUE}, clear=True)
        env.start()
        self.addCleanup(env.stop)
        self.path = Path("cost.py")
        self.path.write_text("due = cents - discount\n")
        mock = patch.object(ai_transport, "request", return_value=ANSWER)
        self.send = mock.start()
        self.addCleanup(mock.stop)

    def cli(self, args, expected=0, plain=False):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = web.code_main(["advise", *args] + ([] if plain else ["--json"]))
        text = out.getvalue() + err.getvalue()
        self.assertEqual(code, expected, text)
        self.assertNotIn(VALUE, text)
        if plain:
            return text
        self.assertFalse(err.getvalue())
        return json.loads(text)

    def test_list_and_preview_every_route_without_network(self):
        entries = self.cli(["--list-providers"])
        self.assertEqual(set(entries), set(ai_providers.PROVIDERS))
        listing = self.cli(["--list-providers"], plain=True)
        for provider, options in entries.items():
            with self.subTest(provider=provider):
                self.assertIn(options["key_env"], listing)
                args = ["--provider", provider, "--model", "sample", "cost.py"]
                if provider == "custom":
                    args += ["--endpoint", HOST]
                elif provider == "cloudflare":
                    args += ["--resource", "a" * 32]
                elif provider == "azure":
                    args += ["--resource", "example-resource"]
                result = self.cli(args)
                self.assertEqual(result["status"], "preview")
                self.assertNotIn("request", result)
                self.assertNotIn("due = cents", str(result))
                self.assertEqual(result["files"], ["cost.py"])
                self.assertEqual(result["key_env"], options["key_env"])
        self.send.assert_not_called()

    def test_reject_invalid_options_and_stale_previews(self):
        for args in ([], ["--provider", "openai"], LOCAL + ["--max-tokens", "511"],
                     LOCAL + ["--max-tokens", "8193"], CLOUD + ["--endpoint", HOST]):
            self.assertEqual(self.cli(args, 2)["status"], "error")
        self.assertIn("Choose --provider", self.cli([], 2, plain=True))
        before = self.cli(LOCAL)["preview_id"]
        other = Path("other.py")
        other.write_bytes(self.path.read_bytes())
        for args in (CUSTOM, CLOUD, LOCAL + ["--language", "es"], LOCAL + ["--max-tokens", "1024"],
                     LOCAL[:-1] + ["other.py"], LOCAL[:3] + ["new", "cost.py"]):
            self.assertIn("mismatch", self.cli(args + ["--send", before], 2)["error"])
        self.path.write_text("due = cents + discount")
        self.assertIn("mismatch", self.cli(LOCAL + ["--send", before], 2)["error"])
        self.send.assert_not_called()

    def test_bad_arguments_never_print_their_values(self):
        for options in (["--api-key", VALUE], ["--provider", VALUE], ["--max-tokens", VALUE]):
            self.assertIn("--help", self.cli(LOCAL + options, 2)["error"])
            self.assertIn("--help", self.cli(LOCAL + options, 2, plain=True))
        self.send.assert_not_called()

    def test_console_key_is_private_in_previews_and_decoded_advice(self):
        synthetic = "asi_" + "Z" * 41 + "-_"
        self.path.write_text(f"data = '{synthetic}'")
        self.assertIn("credential", self.cli(LOCAL + ["--show-request"], 2)["error"])
        self.path.write_text("data = 1")
        self.assertIn("credential", self.cli(LOCAL[:3] + [synthetic, "cost.py"], 2)["error"])
        self.send.assert_not_called()
        self.send.return_value = ANSWER.replace("Subtracts", synthetic)
        digest = self.cli(LOCAL)["preview_id"]
        result = self.cli(LOCAL + ["--send", digest], 2)
        self.assertNotIn(synthetic, str(result))
        self.assertIn("No automatic retry", result["error"])
        self.send.assert_called_once()

    def test_credential_in_log_name_stops_before_file_creation_or_request(self):
        with patch.dict(os.environ, {"ANTI_SLOP_LOCAL_KEY": VALUE}):
            digest = self.cli(LOCAL)["preview_id"]
            for name in (VALUE + ".jsonl", "usage-asi_" + "Z" * 43 + ".jsonl"):
                result = self.cli(LOCAL + ["--send", digest, "--trazum-usage", name], 2)
                self.assertIn("credential", result["error"])
                self.assertFalse(Path(name).exists())
        self.send.assert_not_called()

    def test_confirm_exact_request_and_never_forward_a_cloud_key(self):
        plain = self.cli(LOCAL + ["--show-request"], plain=True)
        self.assertIn("due = cents - discount", plain)
        self.assertNotIn("due = cents", self.cli(LOCAL, plain=True))
        preview = self.cli(LOCAL + ["--show-request"])
        args = ["--send", preview["preview_id"]]
        self.assertIn("--send " + preview["preview_id"], plain)
        display = self.cli(LOCAL + args, plain=True)
        self.assertIn("Unverified model advice", display)
        self.assertIn("Test · Expect 850", display)
        self.send.assert_called_once()
        endpoint, body, key, protocol = self.send.call_args.args
        self.assertEqual((endpoint, key, protocol), (preview["endpoint"], "", "chat"))
        self.assertEqual(len(body), preview["request_bytes"])
        self.assertEqual(json.loads(body), preview["request"])
        self.assertEqual(json.loads(body)["messages"][0]["role"], "system")

    def test_secret_only_from_named_variable_and_separate_from_request(self):
        for args, env in ((CUSTOM, "ANTI_SLOP_SERVER_KEY"), (CLOUD, "OPENROUTER_API_KEY")):
            with self.subTest(env=env):
                options = args + ["--language", "es"]
                preview = self.cli(options + ["--show-request"])
                send = options + ["--send", preview["preview_id"]]
                self.assertIn(env, self.cli(send, 2)["error"])
                self.send.assert_not_called()
                with patch.dict(os.environ, {env: VALUE}):
                    result = self.cli(send)
                    self.assertEqual(result["status"], "unverified")
                    self.assertEqual(result["reviews"], [{"file": "cost.py", **ROW}])
                    self.send.assert_called_once()
                    _, body, key, _ = self.send.call_args.args
                    self.assertEqual(key, VALUE)
                    self.assertIn(b"Spanish", body)
                    self.assertNotIn(VALUE.encode(), body)
                    self.send.reset_mock()

    def test_credential_in_body_or_destination_stops_the_preview(self):
        with patch.dict(os.environ, {"ANTI_SLOP_SERVER_KEY": VALUE}):
            self.path.write_text(f"data = '{VALUE}'")
            self.assertIn("credential", self.cli(CUSTOM + ["--show-request"], 2)["error"])
            self.path.write_text("data = 1")
            args = [s.replace("private.example", VALUE + ".example") for s in CUSTOM]
            self.assertIn("credential", self.cli(args + ["--show-request"], 2)["error"])
        self.send.assert_not_called()

    def test_protect_provider_credentials_even_when_a_different_route_is_selected(self):
        for prefix in ("sk-ant-", "hf_", "gsk_", "AIza", "sk-or-v1-", "xai-", "nvapi-"):
            synthetic = prefix + "ABCD123456" * 4
            self.path.write_text("data = 123")
            self.assertIn("credential", self.cli(LOCAL[:3] + [synthetic, "cost.py"], 2)["error"])
            self.path.write_text(f"data = '{synthetic}'")
            self.assertIn("credential", self.cli(LOCAL, 2)["error"])
        self.send.assert_not_called()

    def test_many_hunks_require_explicit_reselection(self):
        patches = [{"file": "large.ts", "patch": "@@ -1 +1 @@\n-a\n+b\n" * 17}]
        with patch.object(advise.ai_inputs, "collect", return_value=patches):
            self.assertIn("16 diff hunks", self.cli(LOCAL, 2)["error"])
        self.send.assert_not_called()

    def test_incomplete_or_injected_responses_never_become_findings(self):
        index = [{"file": "cost.py"}]
        fenced = "```json\n" + ANSWER + "\n```"
        self.assertEqual(advise._reviews(fenced, index, VALUE), [{"file": "cost.py", **ROW}])
        for bad in (None, {}, dict(ROW, id=1.0), dict(ROW, id=True), dict(ROW, id=2),
                    dict(ROW, file="foreign.py"), dict(ROW, change=" "), dict(ROW, test="x" * 601),
                    dict(ROW, impact=[]), dict(ROW, change="x\n::error::escape"),
                    dict(ROW, change="https://example.org"), dict(ROW, change=VALUE)):
            with self.assertRaisesRegex(ValueError, "complete JSON"):
                advise._reviews(json.dumps({"reviews": [bad]}), index, VALUE)
        for raw in ("[]", "{}", "bad", '{"reviews":null}', '{"reviews":[]}', '{"reviews":[],"reviews":[]}',
                    ANSWER + ANSWER, '{"reviews":NaN}'):
            with self.assertRaisesRegex(ValueError, "complete JSON"):
                advise._reviews(raw, index, VALUE)
        self.send.return_value = ANSWER.replace("Subtracts", "mock-credential-9\\u003274")
        with patch.dict(os.environ, {"OPENROUTER_API_KEY": VALUE}):
            digest = self.cli(CLOUD)["preview_id"]
            self.assertIn("No automatic retry", self.cli(CLOUD + ["--send", digest], 2)["error"])
        self.send.assert_called_once()


class WireContracts(unittest.TestCase):
    def test_all_presets_through_the_cli_with_simulated_http(self):
        chat = {"choices": [{"finish_reason": "stop", "message": {"role": "assistant", "content": ANSWER}}]}
        replies = {"chat": chat,
                   "responses": {"status": "completed", "output": [
                       {"type": "message", "role": "assistant", "status": "completed",
                        "content": [{"type": "output_text", "text": ANSWER}]}]},
                   "anthropic": {"type": "message", "role": "assistant", "stop_reason": "end_turn",
                                 "content": [{"type": "text", "text": ANSWER}]},
                   "gemini": {"candidates": [{"finishReason": "STOP", "content": {
                       "role": "model", "parts": [{"text": ANSWER}]}}]}}
        sample = [{"file": "cost.py", "source": "due = cents - discount\n"}]
        for name, route in ai_providers.PROVIDERS.items():
            local = route.url.startswith("http://")
            args = ["advise", "--json", "--provider", name, "--model", "sample", "cost.py"]
            if name in ("azure", "cloudflare"):
                args.extend(["--resource", "a" * 32])
            if name == "custom":
                args.extend(["--endpoint", HOST])
            with self.subTest(provider=name), patch.object(advise.ai_inputs, "collect", return_value=sample), \
                    patch.dict(os.environ, {route.key_env: VALUE}, clear=True), \
                    patch("http.client.HTTPSConnection") as https, patch("http.client.HTTPConnection") as http:
                conn = (http if local else https).return_value
                response = conn.getresponse.return_value
                response.status = 200
                response.getheader.return_value = None
                response.read.return_value = json.dumps(replies[route.protocol]).encode()
                with redirect_stdout(io.StringIO()) as out:
                    self.assertEqual(web.code_main(args + ["--show-request"]), 0)
                preview = json.loads(out.getvalue())
                conn.request.assert_not_called()
                with redirect_stdout(io.StringIO()) as out:
                    self.assertEqual(web.code_main(args + ["--send", preview["preview_id"]]), 0, out.getvalue())
                self.assertEqual(json.loads(out.getvalue())["reviews"], [{"file": "cost.py", **ROW}])
                (https if local else http).assert_not_called()
                conn.request.assert_called_once()
                conn.set_debuglevel.assert_called_once_with(0)
                self.assertEqual(conn.method_calls[0][0], "set_debuglevel")
                method, path, body, headers = conn.request.call_args.args
                self.assertEqual(method, "POST")
                self.assertTrue(preview["endpoint"].endswith(path))
                self.assertEqual(json.loads(body), preview["request"])
                self.assertNotIn(VALUE.encode(), body)
                self.assertNotIn(VALUE, out.getvalue())
                auth = {"azure": "api-key", "anthropic": "x-api-key", "gemini": "x-goog-api-key"}.get(
                    name, "Authorization")
                self.assertEqual(headers[auth], ("Bearer " if auth == "Authorization" else "") + VALUE)
