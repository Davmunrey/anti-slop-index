# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Send one explicit review request, with no redirects or retries."""
import http.client
import ipaddress
import json
import re
from contextlib import closing

from . import ai_native

DEFAULT_ENDPOINT = "https://api.openai.com/v1/chat/completions"
MAX_RESPONSE = 256 * 1024
TIMEOUT = 30
# A model on the same machine may need minutes on a CPU: reading 8 to 13 KB for the first time took up to 861 seconds
# on a free runner. The review workflow leaves 20 minutes for its last request. Remote providers keep the short limit.
LOCAL_TIMEOUT = 1140

# Accept a literal origin and path. URL normalization must never silently
# remove whitespace, change the destination or turn a path into another URL.
_URL = re.compile(r"(?i:(https?))://([A-Za-z0-9.-]+|\[[0-9A-Fa-f:.]+\])(?::([0-9]{1,5}))?"
                  r"(/(?:[A-Za-z0-9._~-]+/)*(?:chat/completions|responses|messages|[A-Za-z0-9._-]+:generateContent))", re.ASCII)
_LABEL = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?")
_BAD_URL = ("Use HTTPS or HTTP on 127.0.0.1 or [::1] with an explicit port. "
            "End the URL in /chat/completions without credentials, query or fragment.")
_BAD_RESPONSE = "Expected one complete assistant text response in at most 256 KiB."
_STATUS = {
    401: "The provider rejected the API key. Check its value and permissions.",
    403: "The provider denied access. Check the API key and model permissions.",
    429: "The provider rate limit or quota was reached. Check the account before retrying.",
}


def is_azure_chat(url):
    """Only use Azure's key header for a single resource on its v1 endpoint."""
    return re.fullmatch(r"https://[A-Za-z0-9-]+\.openai\.azure\.com/openai/v1/chat/completions", url) is not None


def _valid_host(host):
    if not host.startswith("[") and not re.fullmatch(r"[0-9.]+", host):
        return len(host) <= 253 and all(_LABEL.fullmatch(part) for part in host.split("."))
    try:
        address = ipaddress.ip_address(host.strip("[]"))
    except ValueError:
        return False
    return (address.version == 6) == host.startswith("[")


def _endpoint(url, protocol="chat"):
    match = _URL.fullmatch(url) if isinstance(url, str) and len(url) <= 2048 else None
    if not match:
        raise ValueError(_BAD_URL)
    scheme, host, port, path = match.groups()
    if protocol == "chat":
        if not path.endswith("/chat/completions"):
            raise ValueError(_BAD_URL)
    elif protocol == "responses":
        if url not in (DEFAULT_ENDPOINT.replace("chat/completions", "responses"),
                       "https://opencode.ai/inference/openai/v1/responses"):
            raise ValueError(_BAD_URL)
    elif url != ai_native.endpoint(protocol, path.split("/")[-1].split(":")[0]):
        raise ValueError(_BAD_URL)
    local_http = scheme.lower() == "http"
    if local_http and (host not in ("127.0.0.1", "[::1]") or port is None):
        raise ValueError(_BAD_URL)
    port = int(port or "443")
    if not _valid_host(host) or not 1 <= port <= 65535 or {".", ".."}.intersection(path.split("/")):
        raise ValueError(_BAD_URL)
    return local_http, host.strip("[]"), port, path


def validate_endpoint(url: str, protocol="chat") -> None:
    """Validate the destination before assembling the source payload."""
    _endpoint(url, protocol)


def unique_fields(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("Duplicate JSON field.")
    return fields


def invalid_number(value):
    raise ValueError("Expected a finite JSON number.")


def _read(reply):
    length = reply.getheader("Content-Length")
    transfer = reply.getheader("Transfer-Encoding")
    if (reply.getheader("Content-Range") is not None
            or transfer is not None and (length is not None or transfer.lower() != "chunked")):
        raise ValueError
    if length is not None and (not re.fullmatch(r"[0-9]{1,10}", length) or int(length) > MAX_RESPONSE):
        raise ValueError
    data = reply.read(MAX_RESPONSE + 1)
    if len(data) > MAX_RESPONSE or length is not None and len(data) != int(length):
        raise ValueError
    return json.loads(data.decode("utf-8"), object_pairs_hook=unique_fields, parse_constant=invalid_number)


def _content(data, key):
    if not isinstance(data, dict) or data.get("error") is not None:
        raise ValueError
    choices = data.get("choices")
    if not isinstance(choices, list) or len(choices) != 1:
        raise ValueError
    choice = choices[0]
    if not isinstance(choice, dict) or choice.get("finish_reason") != "stop":
        raise ValueError
    message = choice.get("message")
    if (not isinstance(message, dict) or message.get("role") != "assistant"
            or message.get("refusal") is not None or message.get("function_call") is not None
            or message.get("tool_calls") not in (None, [])):
        raise ValueError
    text = message.get("content")
    if not isinstance(text, str) or not text.strip() or (key and key in text):
        raise ValueError
    text.encode("utf-8")  # JSON escapes can encode an unpaired surrogate.
    return text


def _post(url: str, body: bytes, key: str, protocol: str):
    """Send exactly one request and decode a bounded JSON envelope."""
    local_http, host, port, path = _endpoint(url, protocol)
    anonymous = local_http and key == ""
    if not anonymous and (not isinstance(key, str) or len(key) > 4096 or not re.fullmatch(r"[A-Za-z0-9._~+/-]+=*", key)):
        raise ValueError("Pass a single nonempty token as the API key.")
    if not isinstance(body, bytes) or not body:
        raise ValueError("Expected a nonempty request body in bytes.")
    headers = {"Accept": "application/json", "Content-Type": "application/json"}
    if protocol != "chat":
        headers.update(ai_native.headers(protocol, key))
    elif is_azure_chat(url):
        headers["api-key"] = key
    elif key:
        headers["Authorization"] = "Bearer " + key
    connect = http.client.HTTPConnection if local_http else http.client.HTTPSConnection
    try:
        with closing(connect(host, port, timeout=LOCAL_TIMEOUT if local_http else TIMEOUT)) as conn:
            # Embedding applications may enable wire traces globally, including headers and source.
            conn.set_debuglevel(0)
            conn.request("POST", path, body, headers)
            reply = conn.getresponse()
            if reply.status == 200:
                return _read(reply)
            error = _STATUS.get(reply.status, "The provider rejected the request. Check the endpoint and model.")
    except (OSError, http.client.HTTPException):
        error = "Could not complete the request. Check the connection and provider."
    except (ValueError, OverflowError, RecursionError):
        error = _BAD_RESPONSE
    # Raise outside the handler so a chained exception cannot expose private data.
    raise ValueError(error)


def request(url: str, body: bytes, key: str, protocol="chat", *, on_usage=None) -> str:
    """Keep provider bodies, source text and credentials out of diagnostics."""
    data = _post(url, body, key, protocol)
    if on_usage is not None and isinstance(data, dict) and data.get("error") is None:
        # A paid request can return partial or invalid advice. Count it before parsing the text.
        on_usage(data.get("usageMetadata" if protocol == "gemini" else "usage"))
    try:
        if protocol == "chat":
            return _content(data, key)
        text = ai_native.content(protocol, data)
        if key not in text:
            return text
    except ValueError:
        pass
    raise ValueError(_BAD_RESPONSE)
