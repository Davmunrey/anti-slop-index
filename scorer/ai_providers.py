# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Explicit destinations and isolated credentials for optional model reviews."""
import re
from typing import NamedTuple

from . import ai_native, ai_transport
from .verify_sensitive import inspect_sensitive

_DEFAULT_LIMIT_FIELD = "max_tokens"


class Route(NamedTuple):
    url: str
    key_env: str
    protocol: str = "chat"
    token_field: str = _DEFAULT_LIMIT_FIELD


def _chat(base, key, *, modern=False):
    return Route(base + "/chat/completions", key, "chat", "max_completion_tokens" if modern else _DEFAULT_LIMIT_FIELD)


# A preset owns its destination. A custom destination never inherits a cloud key.
PROVIDERS = {
    "openai": Route("https://api.openai.com/v1/responses", "OPENAI_API_KEY", "responses"),
    "openai-chat": _chat("https://api.openai.com/v1", "OPENAI_API_KEY", modern=True),
    "azure": _chat("https://{resource}.openai.azure.com/openai/v1", "AZURE_OPENAI_API_KEY", modern=True),
    "cloudflare": _chat("https://api.cloudflare.com/client/v4/accounts/{resource}/ai/v1", "CLOUDFLARE_API_TOKEN"),
    "anthropic": Route("https://api.anthropic.com/v1/messages", "ANTHROPIC_API_KEY", "anthropic"),
    "gemini": Route("https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                    "GEMINI_API_KEY", "gemini"),
    "openrouter": _chat("https://openrouter.ai/api/v1", "OPENROUTER_API_KEY", modern=True),
    "opencode": _chat("https://opencode.ai/inference/openai/v1", "OPENCODE_API_KEY"),
    "opencode-go": _chat("https://opencode.ai/inference/go/openai/v1", "OPENCODE_API_KEY"),
    "opencode-responses": Route("https://opencode.ai/inference/openai/v1/responses",
                                "OPENCODE_API_KEY", "responses"),
    "groq": _chat("https://api.groq.com/openai/v1", "GROQ_API_KEY", modern=True),
    "mistral": _chat("https://api.mistral.ai/v1", "MISTRAL_API_KEY"),
    "deepseek": _chat("https://api.deepseek.com", "DEEPSEEK_API_KEY"),
    "together": _chat("https://api.together.ai/v1", "TOGETHER_API_KEY"),
    "fireworks": _chat("https://api.fireworks.ai/inference/v1", "FIREWORKS_API_KEY", modern=True),
    "nvidia": _chat("https://integrate.api.nvidia.com/v1", "NVIDIA_API_KEY"),
    "huggingface": _chat("https://router.huggingface.co/v1", "HF_TOKEN"),
    "cerebras": _chat("https://api.cerebras.ai/v1", "CEREBRAS_API_KEY", modern=True),
    "xai": _chat("https://api.x.ai/v1", "XAI_API_KEY", modern=True),
    "minimax": _chat("https://api.minimax.io/v1", "MINIMAX_API_KEY", modern=True),
    "kimi": _chat("https://api.moonshot.ai/v1", "MOONSHOT_API_KEY"),
    "zai": _chat("https://api.z.ai/api/paas/v4", "ZAI_API_KEY"),
    "cohere": _chat("https://api.cohere.ai/compatibility/v1", "COHERE_API_KEY"),
    "deepinfra": _chat("https://api.deepinfra.com/v1/openai", "DEEPINFRA_API_KEY"),
    "digitalocean": _chat("https://inference.do-ai.run/v1", "MODEL_ACCESS_KEY", modern=True),
    "sambanova": _chat("https://api.sambanova.ai/v1", "SAMBANOVA_API_KEY"),
    "baseten": _chat("https://inference.baseten.co/v1", "BASETEN_API_KEY"),
    "vercel": _chat("https://ai-gateway.vercel.sh/v1", "AI_GATEWAY_API_KEY"),
    "ollama-cloud": _chat("https://ollama.com/v1", "OLLAMA_API_KEY"),
    "litellm": _chat("http://127.0.0.1:4000/v1", "LITELLM_API_KEY"),
    "ollama": _chat("http://127.0.0.1:11434/v1", "ANTI_SLOP_LOCAL_KEY"),
    "lmstudio": _chat("http://127.0.0.1:1234/v1", "ANTI_SLOP_LOCAL_KEY"),
    "vllm": _chat("http://127.0.0.1:8000/v1", "ANTI_SLOP_LOCAL_KEY"),
    "sglang": _chat("http://127.0.0.1:30000/v1", "ANTI_SLOP_LOCAL_KEY"),
    "llamacpp": _chat("http://127.0.0.1:8080/v1", "ANTI_SLOP_LOCAL_KEY"),
    "custom": Route("", "ANTI_SLOP_SERVER_KEY"),
}


def resolve(provider, model, endpoint=None, resource=None):
    name = model.removeprefix("@cf/") if provider == "cloudflare" else model
    if (not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_:/@.+-]{0,191}", name)
            or "://" in name or ".." in name or inspect_sensitive(model)):
        raise ValueError("Supply a model ID from your provider.")
    route = PROVIDERS[provider]
    if provider == "azure":
        if not isinstance(resource, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]{0,61}[A-Za-z0-9]", resource):
            raise ValueError("Use --resource with a single Azure resource name, 2 to 63 letters, digits or hyphens.")
    elif provider == "cloudflare":
        if not isinstance(resource, str) or not re.fullmatch(r"[0-9A-Fa-f]{32}", resource):
            raise ValueError("Use --resource with the 32 hexadecimal digits of your Cloudflare account ID.")
    elif resource is not None:
        raise ValueError("Use --resource only with Azure or Cloudflare.")
    if provider == "custom":
        route = route._replace(url=endpoint or "")
    elif endpoint is not None:
        raise ValueError("Use --provider custom with --endpoint and a separate server key.")
    elif resource is not None:
        route = route._replace(url=route.url.format(resource=resource))
    elif route.protocol in ("anthropic", "gemini"):
        route = route._replace(url=ai_native.endpoint(route.protocol, model))
    ai_transport.validate_endpoint(route.url, route.protocol)
    return route


def payload(route, model, system, prompt, limit):
    if route.protocol != "chat":
        return ai_native.payload(route.protocol, model, system, prompt, limit)
    data = {"model": model, route.token_field: limit,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}]}
    if route.url == ai_transport.DEFAULT_ENDPOINT or ai_transport.is_azure_chat(route.url):
        data.update(store=False, response_format={"type": "json_object"})
    if route.url == PROVIDERS["minimax"].url:
        data["reasoning_split"] = True
    return data
