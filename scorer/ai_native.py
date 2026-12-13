# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Format a single text review for Messages, generateContent or Responses."""
import re

_BAD_REPLY = "Expected one complete text answer from the provider."


def endpoint(provider: str, model: str) -> str:
    """Only a bare model ID can enter the Gemini URL."""
    if not isinstance(model, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}", model):
        raise ValueError("Use a bare model ID without a URL, path or query.")
    if provider == "anthropic":
        return "https://api.anthropic.com/v1/messages"
    if provider == "gemini":
        return f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    if provider == "responses":
        return "https://api.openai.com/v1/responses"
    raise ValueError("Unknown native provider.")


def headers(provider: str, key: str) -> dict:
    if not isinstance(key, str) or not re.fullmatch(r"[!-~]{1,4096}", key):
        raise ValueError("Expected one nonempty API key.")
    if provider == "anthropic":
        return {"x-api-key": key, "anthropic-version": "2026-10-21"}
    if provider == "gemini":
        return {"x-goog-api-key": key}
    if provider == "responses":
        return {"Authorization": "Bearer " + key}
    raise ValueError("Unknown native provider.")


def payload(provider: str, model: str, system: str, prompt: str, max_tokens: int) -> dict:
    endpoint(provider, model)
    if (not all(isinstance(s, str) and s.strip() for s in (system, prompt))
            or type(max_tokens) is not int or max_tokens < 1):
        raise ValueError("Expected review instructions, input text and a positive token limit.")
    if provider == "anthropic":
        return {"model": model, "system": system, "max_tokens": max_tokens,
                "messages": [{"role": "user", "content": prompt}]}
    if provider == "responses":
        return {"model": model, "instructions": system, "input": prompt, "store": False,
                "max_output_tokens": max_tokens, "text": {"format": {"type": "json_object"}}}
    return {"systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"maxOutputTokens": max_tokens, "responseMimeType": "application/json"}}


def _single(items):
    if not isinstance(items, list) or len(items) != 1 or not isinstance(items[0], dict):
        raise ValueError(_BAD_REPLY)
    return items[0]


def _check_safety(data):
    ratings = data.get("safetyRatings", [])
    if not isinstance(ratings, list) or any(
            not isinstance(r, dict) or r.get("blocked", False) is not False for r in ratings):
        raise ValueError(_BAD_REPLY)


def _gemini_part(response):
    feedback = response.get("promptFeedback", {})
    if not isinstance(feedback, dict) or "blockReason" in feedback:
        raise ValueError(_BAD_REPLY)
    _check_safety(feedback)
    candidate = _single(response.get("candidates"))
    _check_safety(candidate)
    message = candidate.get("content")
    if (candidate.get("finishReason") != "STOP" or not isinstance(message, dict)
            or message.get("role") != "model"):
        raise ValueError(_BAD_REPLY)
    part = _single(message.get("parts"))
    # A part can also carry a tool call, executable code, media or internal reasoning.
    if part.keys() - {"text", "thought", "thoughtSignature"} or part.get("thought", False) is not False:
        raise ValueError(_BAD_REPLY)
    return part


def _responses_part(response):
    output = response.get("output")
    if (response.get("object", "response") != "response" or response.get("status") != "completed"
            or response.get("incomplete_details") is not None or not isinstance(output, list)):
        raise ValueError(_BAD_REPLY)
    messages = []
    for item in output:
        if not isinstance(item, dict) or "type" not in item:
            raise ValueError(_BAD_REPLY)
        if item.get("type") == "reasoning" and item.get("status") in (None, "completed"):
            continue  # Never read or return a reasoning summary as the review.
        if (item.get("type") != "message" or item.get("role") != "assistant"
                or item.get("status") != "completed" or item.get("phase") not in (None, "final_answer")
                or any(item.get(k) is not None for k in ("refusal", "tool_calls", "function_call"))):
            raise ValueError(_BAD_REPLY)
        messages.append(item)
    part = _single(_single(messages).get("content"))
    if part.get("type") != "output_text" or part.keys() - {"type", "text", "annotations", "logprobs"}:
        raise ValueError(_BAD_REPLY)
    return part


def content(provider: str, response: dict) -> str:
    """Reject partial, blocked and mixed responses without including their contents in errors."""
    if not isinstance(response, dict) or response.get("error") is not None:
        raise ValueError(_BAD_REPLY)
    if provider == "anthropic":
        if (response.get("type") != "message" or response.get("role") != "assistant"
                or response.get("stop_reason") != "end_turn" or response.get("stop_sequence") is not None):
            raise ValueError(_BAD_REPLY)
        part = _single(response.get("content"))
        if part.get("type") != "text" or part.keys() - {"type", "text", "citations"}:
            raise ValueError(_BAD_REPLY)
    elif provider == "gemini":
        part = _gemini_part(response)
    elif provider == "responses":
        part = _responses_part(response)
    else:
        raise ValueError("Unknown native provider.")
    text = part.get("text")
    if not isinstance(text, str) or not text.strip() or re.search(r"[\ud800-\udfff]", text):
        raise ValueError(_BAD_REPLY)
    return text
