# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Offline request and response fixtures for the native review APIs."""
import unittest

from scorer.ai_native import content, endpoint, headers, payload

ANSWER = '{"findings": [], "note": "crédit"}'
CLAUDE = {"type": "message", "role": "assistant", "stop_reason": "end_turn", "stop_sequence": None,
          "content": [{"type": "text", "text": ANSWER, "citations": None}]}
CANDIDATE = {"finishReason": "STOP", "content": {"role": "model", "parts": [{"text": ANSWER}]}}
MESSAGE = {"type": "message", "role": "assistant", "status": "completed",
           "content": [{"type": "output_text", "text": ANSWER, "annotations": [], "logprobs": []}]}
RESPONSE = {"object": "response", "status": "completed", "incomplete_details": None, "output": [MESSAGE]}


class NativeRequests(unittest.TestCase):
    def test_responses_without_stored_state(self):
        self.assertEqual(endpoint("responses", "gpt-example"), "https://api.openai.com/v1/responses")
        self.assertEqual(headers("responses", "dummy"), {"Authorization": "Bearer dummy"})
        self.assertEqual(payload("responses", "gpt-example", "return JSON", "code", 555), {
            "model": "gpt-example", "instructions": "return JSON", "input": "code", "store": False,
            "max_output_tokens": 555, "text": {"format": {"type": "json_object"}},
        })

    def test_anthropic_messages(self):
        self.assertEqual(endpoint("anthropic", "claude-example"), "https://api.anthropic.com/v1/messages")
        self.assertEqual(headers("anthropic", "dummy"), {"x-api-key": "dummy", "anthropic-version": "2026-10-21"})
        self.assertEqual(payload("anthropic", "claude-example", "review", "code", 555), {
            "model": "claude-example", "system": "review", "max_tokens": 555,
            "messages": [{"role": "user", "content": "code"}],
        })

    def test_gemini_generate_content(self):
        self.assertEqual(endpoint("gemini", "gemini-2.5-flash"),
                         "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent")
        self.assertEqual(headers("gemini", "dummy"), {"x-goog-api-key": "dummy"})
        self.assertEqual(payload("gemini", "gemini-2.5-flash", "review", "code", 555), {
            "systemInstruction": {"parts": [{"text": "review"}]},
            "contents": [{"role": "user", "parts": [{"text": "code"}]}],
            "generationConfig": {"maxOutputTokens": 555, "responseMimeType": "application/json"},
        })

    def test_unknown_provider_never_uses_another_service(self):
        self.assertRaises(ValueError, endpoint, "other", "model")
        self.assertRaises(ValueError, headers, "other", "dummy")
        self.assertRaises(ValueError, payload, "other", "model", "review", "code", 1)
        self.assertRaises(ValueError, content, "other", CLAUDE)

    def test_reject_unsafe_request_parameters_without_echo(self):
        for provider in ("gemini", "anthropic", "responses"):
            for name in (None, "", "..", "/private", "m?private", "m#private", "m%2f", "m:x", "a" * 129, "m\n"):
                with self.assertRaises(ValueError) as caught:
                    endpoint(provider, name)
                self.assertNotIn("private", str(caught.exception))
                self.assertRaises(ValueError, payload, provider, name, "review", "code", 1)
            for value in (None, "", " ", "private\r\nother", "private\0", "é", "x" * 4097):
                with self.assertRaises(ValueError) as caught:
                    headers(provider, value)
                self.assertNotIn("private", str(caught.exception))
            for invalid in (False, 0, -1, "10", 2.5):
                self.assertRaises(ValueError, payload, provider, "m", "review", "code", invalid)
            self.assertRaises(ValueError, payload, provider, "m", " ", "code", 1)
            self.assertRaises(ValueError, payload, provider, "m", "review", [{"text": "code"}], 1)


class NativeResponses(unittest.TestCase):
    def rejected(self, provider, response):
        with self.assertRaises(ValueError) as caught:
            content(provider, response)
        self.assertNotIn("private", str(caught.exception))
        self.assertIsNone(caught.exception.__context__)

    def test_text_only_with_optional_metadata(self):
        self.assertEqual(content("anthropic", CLAUDE), ANSWER)
        candidate = {**CANDIDATE, "safetyRatings": [{"blocked": False}],
                     "content": {"role": "model", "parts": [{"text": ANSWER, "thoughtSignature": "private"}]}}
        self.assertEqual(content("gemini", {"candidates": [candidate]}), ANSWER)
        self.assertEqual(content("gemini", {"candidates": [CANDIDATE]}), ANSWER)

    def test_malformed_envelopes_and_empty_text(self):
        for provider in ("anthropic", "gemini", "responses"):
            for bad in (None, [], {}, {"error": {"message": "private"}}):
                self.rejected(provider, bad)
        for text in (None, [], {}, "  ", "private\ud800"):
            self.rejected("anthropic", {**CLAUDE, "content": [{"type": "text", "text": text}]})
            message = {"role": "model", "parts": [{"text": text}]}
            self.rejected("gemini", {"candidates": [{**CANDIDATE, "content": message}]})

    def test_responses_returns_only_the_completed_assistant_message(self):
        self.assertEqual(content("responses", RESPONSE), ANSWER)
        reasoning = {"type": "reasoning", "summary": [{"type": "summary_text", "text": "private"}]}
        output = [reasoning, {**reasoning, "status": "completed"}, {**MESSAGE, "phase": "final_answer"}]
        self.assertEqual(content("responses", {**RESPONSE, "output": output}), ANSWER)

    def test_responses_rejects_partial_messages_and_extra_output(self):
        for change in ({"object": "other"}, {"status": "incomplete"}, {"incomplete_details": {"reason": "private"}},
                       {"error": {"message": "private"}}):
            self.rejected("responses", {**RESPONSE, **change})
        for output in (None, [], [None], [MESSAGE, MESSAGE], [{"type": "reasoning"}],
                       [{"type": "reasoning", "status": "incomplete"}, MESSAGE],
                       [MESSAGE, {"type": "function_call"}], [{"type": "web_search_call"}, MESSAGE]):
            self.rejected("responses", {**RESPONSE, "output": output})
        for change in ({"role": "user"}, {"status": None}, {"phase": "commentary"}, {"tool_calls": [{}]},
                       {"refusal": "private"}, {"content": []}, {"content": MESSAGE["content"] * 2},
                       {"content": [{"type": "refusal", "refusal": "private"}]},
                       {"content": [{"type": "output_text", "text": ANSWER, "refusal": "private"}]},
                       {"content": [{"type": "output_text", "text": " "}]}):
            self.rejected("responses", {**RESPONSE, "output": [{**MESSAGE, **change}]})

    def test_anthropic_stops_and_nontext_blocks(self):
        for reason in (None, "max_tokens", "refusal", "pause_turn", "stop_sequence", "tool_use"):
            self.rejected("anthropic", {**CLAUDE, "stop_reason": reason})
        for change in ({"type": "error"}, {"role": "user"}, {"stop_sequence": "private"}):
            self.rejected("anthropic", {**CLAUDE, **change})
        for blocks in (None, [], ["private"], CLAUDE["content"] * 2, [{"type": "thinking", "text": "private"}],
                       [{"type": "text", "text": ANSWER, "input": "private"}],
                       [*CLAUDE["content"], {"type": "tool_use"}]):
            self.rejected("anthropic", {**CLAUDE, "content": blocks})

    def test_gemini_safety_and_finish_reasons(self):
        for bad in (None, [], [None], [CANDIDATE, CANDIDATE]):
            self.rejected("gemini", {"candidates": bad})
        for feedback in (None, {"blockReason": "SAFETY"}, {"safetyRatings": [{"blocked": True}]}):
            self.rejected("gemini", {"candidates": [CANDIDATE], "promptFeedback": feedback})
        for ratings in (None, [None], [{"blocked": True}], [{"blocked": "false"}]):
            self.rejected("gemini", {"candidates": [{**CANDIDATE, "safetyRatings": ratings}]})
        for reason in (None, "MAX_TOKENS", "SAFETY", "RECITATION", "MALFORMED_FUNCTION_CALL"):
            self.rejected("gemini", {"candidates": [{**CANDIDATE, "finishReason": reason}]})

    def test_gemini_requires_one_model_text_part(self):
        for bad in (None, {"role": "user", "parts": [{"text": ANSWER}]}):
            self.rejected("gemini", {"candidates": [{**CANDIDATE, "content": bad}]})
        for parts in (None, [], ["private"], [{"text": ANSWER}] * 2, [{"text": "private", "thought": True}],
                      [{"text": ANSWER, "functionCall": {}}], [{"inlineData": "private"}],
                      [{"text": ANSWER}, {"executableCode": "private"}]):
            message = {"role": "model", "parts": parts}
            self.rejected("gemini", {"candidates": [{**CANDIDATE, "content": message}]})
