"""Minimal OpenAI-compatible provider adapter.

Use an API endpoint and credential you are authorized to access, or a local model server.
"""
from __future__ import annotations

import os

import httpx
from dotenv import load_dotenv

load_dotenv()


class AIProviderError(RuntimeError):
    """Raised when the configured AI provider cannot complete a request."""


def _settings() -> tuple[str, str, str, float, str]:
    base_url = os.getenv("MODX_API_BASE_URL", "").strip().rstrip("/")
    api_key = os.getenv("MODX_API_KEY", "").strip()
    model = os.getenv("MODX_MODEL", "").strip()
    provider = os.getenv("MODX_PROVIDER_NAME", "openai-compatible").strip()
    try:
        timeout = float(os.getenv("MODX_REQUEST_TIMEOUT_SECONDS", "60"))
    except ValueError:
        timeout = 60.0
    return base_url, api_key, model, timeout, provider


def get_model_status() -> dict[str, object]:
    base_url, _, model, timeout, provider = _settings()
    return {
        "provider": provider,
        "model": model or None,
        "base_url": base_url or None,
        "configured": bool(base_url and model),
        "timeout_seconds": timeout,
        "note": "API credentials are never returned by this endpoint.",
    }


async def chat_completion(message: str) -> dict[str, str]:
    base_url, api_key, model, timeout, _ = _settings()
    if not base_url or not model:
        raise AIProviderError(
            "AI provider is not configured. Copy .env.example to .env and set "
            "MODX_API_BASE_URL and MODX_MODEL."
        )

    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": message}],
        "temperature": 0.2,
    }
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(
                f"{base_url}/chat/completions", headers=headers, json=payload
            )
            response.raise_for_status()
            data = response.json()
        reply = data["choices"][0]["message"]["content"]
        if not isinstance(reply, str) or not reply.strip():
            raise ValueError("Provider returned an empty response.")
        return {"reply": reply, "model": str(data.get("model", model))}
    except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as exc:
        raise AIProviderError(f"AI provider request failed: {exc}") from exc


async def agent_completion(messages: list[dict[str, str]]) -> dict[str, str]:
    """Run one bounded agent reasoning step using the configured provider."""
    base_url, api_key, model, timeout, _ = _settings()
    if not base_url or not model:
        raise AIProviderError("Set MODX_API_BASE_URL and MODX_MODEL in .env.")
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    payload = {"model": model, "messages": messages, "temperature": 0.1,
               "response_format": {"type": "json_object"}}
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(f"{base_url}/chat/completions", headers=headers, json=payload)
            response.raise_for_status()
            data = response.json()
        reply = data["choices"][0]["message"]["content"]
        if not isinstance(reply, str) or not reply.strip():
            raise ValueError("Provider returned an empty response.")
        return {"reply": reply, "model": str(data.get("model", model))}
    except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as exc:
        raise AIProviderError(f"Agent model request failed: {exc}") from exc
