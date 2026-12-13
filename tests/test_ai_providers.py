# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Verify preset destinations and wire formats without sending a request."""
import json
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit

from scorer import ai_transport
from scorer.ai_providers import PROVIDERS, payload, resolve

CUSTOM = "https://private.example/v1/chat/completions"
MODEL = "sample-1.0"
TOKEN = "dummy-" + MODEL
ANSWER = '{"findings":[]}'
RESOURCES = {"azure": "review-east", "cloudflare": "0123456789abcdef" * 2}


class ProviderRegistry(unittest.TestCase):
    def test_presets_resolve_and_reject_destination_overrides(self):
        for name in PROVIDERS:
            if name == "custom":
                continue
            with self.subTest(provider=name):
                resource = RESOURCES.get(name)
                route = resolve(name, MODEL, resource=resource)
                self.assertRaises(ValueError, resolve, name, MODEL, CUSTOM, resource)
                self.assertNotEqual(route.key_env, "ANTI_SLOP_SERVER_KEY")
                url = urlsplit(route.url)
                self.assertFalse(url.query or url.fragment or url.username or url.password)
                if url.scheme == "http":
                    self.assertEqual(url.hostname, "127.0.0.1")
                    self.assertIsNotNone(url.port)
                    self.assertIn(route.key_env, ("ANTI_SLOP_LOCAL_KEY", "LITELLM_API_KEY"))
                else:
                    self.assertEqual(url.scheme, "https")
                    self.assertNotIn(route.key_env, ("ANTI_SLOP_LOCAL_KEY", "LITELLM_API_KEY"))
                data = payload(route, MODEL, "return JSON", "code", 640)
                if route.protocol == "chat":
                    self.assertTrue(url.path.endswith("/chat/completions"))
                    self.assertEqual(data["model"], MODEL)
                    self.assertEqual(data["messages"], [{"role": "system", "content": "return JSON"},
                                                        {"role": "user", "content": "code"}])
                    self.assertEqual({k: data[k] for k in ("max_tokens", "max_completion_tokens") if k in data},
                                     {route.token_field: 640})

    def test_custom_uses_a_separate_credential_and_requires_a_chat_url(self):
        for url in (CUSTOM, "http://127.0.0.1:8080/chat/completions", ai_transport.DEFAULT_ENDPOINT):
            route = resolve("custom", "vendor/model:tag", url)
            self.assertEqual((route.url, route.protocol, route.key_env), (url, "chat", "ANTI_SLOP_SERVER_KEY"))
        for bad in (None, "", CUSTOM + "?key=private", "https://private.example/v1/messages",
                    "https://private.example/v1/responses", "http://private.example/v1/chat/completions"):
            self.assertRaises(ValueError, resolve, "custom", MODEL, bad)

    def test_resource_cannot_override_a_host_or_path(self):
        for value in (None, "", "private.example", "name?key=private", "s/name", "s:name", "s@private",
                      "a\n", "a#frag", "a%2fb", "a b", "a_b", "é", "-start", "end-", "x" * 64, 42):
            for name in RESOURCES:
                with self.assertRaises(ValueError) as caught:
                    resolve(name, MODEL, resource=value)
                self.assertNotIn("private", str(caught.exception))
        for value in ("a" * 31, "a" * 33, "Z" * 32):
            self.assertRaises(ValueError, resolve, "cloudflare", MODEL, resource=value)
        self.assertRaises(ValueError, resolve, "azure", MODEL, resource="a")
        for name in ("openai", "gemini", "custom"):
            self.assertRaises(ValueError, resolve, name, MODEL, CUSTOM if name == "custom" else None, "review")
        self.assertEqual(resolve("azure", MODEL, resource="x" * 63).url,
                         "https://" + "x" * 63 + ".openai.azure.com/openai/v1/chat/completions")

    def test_cloudflare_model_prefix_is_specific_to_workers_ai(self):
        model = "@cf/meta/llama-3.1-8b-instruct"
        route = resolve("cloudflare", model, resource=RESOURCES["cloudflare"])
        self.assertEqual(payload(route, model, "JSON", "code", 640)["model"], model)
        self.assertNotIn("@cf", route.url)
        self.assertRaises(ValueError, resolve, "openai-chat", model)
        for invalid in ("@cf/", "@cf//model", "@cf/../model", "@other/vendor/model"):
            self.assertRaises(ValueError, resolve, "cloudflare", invalid, resource=RESOURCES["cloudflare"])

    def test_model_cannot_supply_a_url_or_change_the_gemini_path(self):
        for model in ("", "a" * 193, "https://private.example", "vendor/../private", "model?private", "model\n"):
            with self.assertRaises(ValueError) as caught:
                resolve("openrouter", model)
            self.assertNotIn("private", str(caught.exception))
        for model in ("vendor/model", "model:generateContent", "model@private"):
            self.assertRaises(ValueError, resolve, "gemini", model)
        self.assertEqual(resolve("openrouter", "vendor/model:tag").url,
                         "https://openrouter.ai/api/v1/chat/completions")

    def test_model_id_cannot_be_a_recognized_credential(self):
        synthetic = "ghp_" + "abcdefghijk9" * 3
        for name in ("openai", "gemini", "ollama"):
            with self.assertRaises(ValueError) as caught:
                resolve(name, synthetic)
            self.assertNotIn(synthetic, str(caught.exception))

    def test_gateway_credentials_and_local_ports(self):
        for name, origin, env in (
                ("digitalocean", "https://inference.do-ai.run/v1", "MODEL_ACCESS_KEY"),
                ("deepinfra", "https://api.deepinfra.com/v1/openai", "DEEPINFRA_API_KEY"),
                ("sambanova", "https://api.sambanova.ai/v1", "SAMBANOVA_API_KEY"),
                ("baseten", "https://inference.baseten.co/v1", "BASETEN_API_KEY"),
                ("vercel", "https://ai-gateway.vercel.sh/v1", "AI_GATEWAY_API_KEY"),
                ("sglang", "http://127.0.0.1:30000/v1", "ANTI_SLOP_LOCAL_KEY"),
                ("llamacpp", "http://127.0.0.1:8080/v1", "ANTI_SLOP_LOCAL_KEY")):
            route = resolve(name, MODEL)
            self.assertEqual((route.url, route.key_env), (origin + "/chat/completions", env))

    def test_chat_options_are_specific_to_the_selected_service(self):
        def chat(name):
            return payload(resolve(name, MODEL), MODEL, "return JSON", "code", 640)

        direct = chat("openai-chat")
        self.assertEqual(direct["max_completion_tokens"], 640)
        self.assertIs(direct["store"], False)
        self.assertEqual(direct["response_format"], {"type": "json_object"})
        self.assertIs(chat("minimax")["reasoning_split"], True)
        for name in ("ollama", "mistral", "opencode-go"):
            data = chat(name)
            self.assertEqual(data["max_tokens"], 640)
            self.assertNotIn("store", data)
            self.assertNotIn("response_format", data)
            self.assertNotIn("reasoning_split", data)
        self.assertEqual(resolve("ollama", MODEL).url, "http://127.0.0.1:11434/v1/chat/completions")
        self.assertEqual(resolve("opencode-go", MODEL).url,
                         "https://opencode.ai/inference/go/openai/v1/chat/completions")


class NativeTransport(unittest.TestCase):
    def setUp(self):
        secure = patch("http.client.HTTPSConnection")
        local = patch("http.client.HTTPConnection")
        self.https, self.http = secure.start(), local.start()
        self.addCleanup(secure.stop)
        self.addCleanup(local.stop)
        self.conn = self.https.return_value
        self.reply = self.conn.getresponse.return_value
        self.reply.status = 200
        self.reply.getheader.return_value = None

    def send(self, name, credential=TOKEN):
        route = resolve(name, MODEL, resource=RESOURCES.get(name))
        data = payload(route, MODEL, "return JSON", "private review", 640)
        return ai_transport.request(route.url, json.dumps(data).encode(), credential, route.protocol)

    def check_request(self, name, env, host, path, auth, response):
        self.reply.read.return_value = json.dumps(response).encode()
        self.assertEqual(self.send(name), ANSWER)
        self.assertEqual(resolve(name, MODEL, resource=RESOURCES.get(name)).key_env, env)
        self.https.assert_called_once_with(host, 443, timeout=ai_transport.TIMEOUT)
        self.conn.request.assert_called_once()
        method, target, body, headers = self.conn.request.call_args.args
        self.assertEqual((method, target), ("POST", path))
        self.assertEqual(headers, {"Accept": "application/json", "Content-Type": "application/json", **auth})
        self.assertNotIn(TOKEN.encode(), body)
        self.assertIn(b"private review", body)
        self.conn.close.assert_called_once()
        self.http.assert_not_called()
        self.https.reset_mock()
        return json.loads(body)

    def test_resource_specific_authentication_and_empty_tool_calls(self):
        message = {"role": "assistant", "content": ANSWER, "tool_calls": []}
        reply = {"choices": [{"finish_reason": "stop", "message": message}]}
        azure = self.check_request("azure", "AZURE_OPENAI_API_KEY", "review-east.openai.azure.com",
                                   "/openai/v1/chat/completions", {"api-key": TOKEN}, reply)
        self.assertEqual(azure["max_completion_tokens"], 640)
        self.assertIs(azure["store"], False)
        cloudflare = self.check_request(
            "cloudflare", "CLOUDFLARE_API_TOKEN", "api.cloudflare.com",
            "/client/v4/accounts/" + RESOURCES["cloudflare"] + "/ai/v1/chat/completions",
            {"Authorization": "Bearer " + TOKEN}, reply)
        self.assertEqual(cloudflare["max_tokens"], 640)
        self.assertNotIn("store", cloudflare)

    def test_chat_does_not_accept_other_falsy_types_as_an_empty_list(self):
        for calls in ("", "[]", False, 0, {}, [{}]):
            message = {"role": "assistant", "content": ANSWER, "tool_calls": calls}
            self.reply.read.return_value = json.dumps({"choices": [{"finish_reason": "stop",
                                                                     "message": message}]}).encode()
            self.assertRaises(ValueError, self.send, "cloudflare")

    def test_anthropic_and_gemini_only_send_their_own_key_header(self):
        data = self.check_request(
            "anthropic", "ANTHROPIC_API_KEY", "api.anthropic.com", "/v1/messages",
            {"x-api-key": TOKEN, "anthropic-version": "2026-10-21"},
            {"type": "message", "role": "assistant", "stop_reason": "end_turn",
             "content": [{"type": "text", "text": ANSWER}]})
        self.assertEqual(data["max_tokens"], 640)
        data = self.check_request(
            "gemini", "GEMINI_API_KEY", "generativelanguage.googleapis.com", "/v1beta/models/sample-1.0:generateContent",
            {"x-goog-api-key": TOKEN},
            {"candidates": [{"finishReason": "STOP", "content": {"role": "model", "parts": [{"text": ANSWER}]}}]})
        self.assertEqual(data["generationConfig"]["maxOutputTokens"], 640)

    def test_responses_origins_have_separate_keys_and_disable_storage(self):
        for name, env, host, path in (
                ("openai", "OPENAI_API_KEY", "api.openai.com", "/v1/responses"),
                ("opencode-responses", "OPENCODE_API_KEY", "opencode.ai", "/inference/openai/v1/responses")):
            data = self.check_request(name, env, host, path, {"Authorization": "Bearer " + TOKEN}, {
                "status": "completed", "output": [{"type": "reasoning"},
                    {"type": "message", "role": "assistant", "status": "completed",
                     "content": [{"type": "output_text", "text": ANSWER}]}]})
            self.assertIs(data["store"], False)
            self.assertEqual(data["max_output_tokens"], 640)

    def test_protocol_and_host_must_match_before_connecting(self):
        for name in ("anthropic", "gemini", "openai", "opencode-responses"):
            route = resolve(name, MODEL)
            path = urlsplit(route.url).path
            for host in ("https://private.example", "http://127.0.0.1:8888"):
                self.assertRaises(ValueError, ai_transport.request, host + path, b"{}", TOKEN, route.protocol)
            self.assertRaises(ValueError, ai_transport.request, route.url, b"{}", TOKEN, "chat")
            self.assertRaises(ValueError, self.send, name, "")
        self.https.assert_not_called()
        self.http.assert_not_called()

    def test_reply_must_not_repeat_a_credential_or_expose_errors(self):
        for response in ({"error": {"message": "private review " + TOKEN}},
                         {"type": "message", "role": "assistant", "stop_reason": "end_turn",
                          "content": [{"type": "text", "text": "private review " + TOKEN}]}):
            self.reply.read.return_value = json.dumps(response).encode().replace(b"dummy-", b"dummy\\u002d")
            with self.assertRaises(ValueError) as caught:
                self.send("anthropic")
            self.assertIsNone(caught.exception.__context__)
            self.assertNotIn(TOKEN, str(caught.exception))
            self.assertNotIn("private", str(caught.exception))
            self.conn.request.assert_called_once()
            self.conn.close.assert_called_once()
            self.https.reset_mock()
