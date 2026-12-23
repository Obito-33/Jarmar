"""OpenAI-compatible multi-provider router with legacy single-provider fallback."""
from __future__ import annotations

import json
import os

import httpx
from dotenv import load_dotenv

load_dotenv()


class AIProviderError(RuntimeError):
    """Raised when a configured AI provider cannot complete a request."""


def _providers() -> list[dict[str, str]]:
    raw = os.getenv("JARMAR_PROVIDERS_JSON", "").strip()
    if raw:
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise AIProviderError("JARMAR_PROVIDERS_JSON must contain valid JSON.") from exc
        if not isinstance(parsed, list) or not parsed:
            raise AIProviderError("JARMAR_PROVIDERS_JSON must be a non-empty array.")
        providers = []
        for item in parsed:
            if not isinstance(item, dict):
                continue
            entry = {key: str(item.get(key, "")).strip() for key in ("id", "name", "base_url", "model", "api_key")}
            if entry["id"] and entry["base_url"] and entry["model"]:
                entry["base_url"] = entry["base_url"].rstrip("/")
                providers.append(entry)
        if not providers:
            raise AIProviderError("No valid model profiles found. Each needs id, base_url and model.")
        return providers
    base_url = os.getenv("MODX_API_BASE_URL", "").strip().rstrip("/")
    model = os.getenv("MODX_MODEL", "").strip()
    if not base_url or not model:
        return []
    return [{
        "id": "default",
        "name": os.getenv("MODX_PROVIDER_NAME", "default").strip() or "default",
        "base_url": base_url,
        "model": model,
        "api_key": os.getenv("MODX_API_KEY", "").strip(),
    }]


def get_model_status() -> dict[str, object]:
    providers = _providers()
    public = [{"id": p["id"], "name": p["name"] or p["id"], "model": p["model"],
               "base_url": p["base_url"]} for p in providers]
    default_id = os.getenv("JARMAR_DEFAULT_MODEL", "").strip()
    if default_id not in {p["id"] for p in providers}:
        default_id = providers[0]["id"] if providers else ""
    return {"configured": bool(providers), "default_model_id": default_id,
            "providers": public, "note": "Credentials are never returned by this endpoint."}


def _select_provider(provider_id: str | None) -> dict[str, str]:
    providers = _providers()
    if not providers:
        raise AIProviderError("Configure a local model or authorized provider in your .env file.")
    selected_id = provider_id or os.getenv("JARMAR_DEFAULT_MODEL", "").strip()
    selected = next((p for p in providers if p["id"] == selected_id), None)
    return selected or providers[0]


async def _completion(messages: list[dict[str, str]], provider_id: str | None, temperature: float,
                      json_mode: bool = False) -> dict[str, str]:
    provider = _select_provider(provider_id)
    try:
        timeout = float(os.getenv("MODX_REQUEST_TIMEOUT_SECONDS", "90"))
    except ValueError:
        timeout = 90.0
    headers = {"Content-Type": "application/json"}
    if provider["api_key"]:
        headers["Authorization"] = f"Bearer {provider['api_key']}"
    payload: dict[str, object] = {"model": provider["model"], "messages": messages, "temperature": temperature}
    if json_mode:
        payload["response_format"] = {"type": "json_object"}
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(f"{provider['base_url']}/chat/completions", headers=headers, json=payload)
            response.raise_for_status()
            data = response.json()
        reply = data["choices"][0]["message"]["content"]
        if not isinstance(reply, str) or not reply.strip():
            raise ValueError("Provider returned an empty response.")
        return {"reply": reply, "model": str(data.get("model", provider["model"])),
                "provider_id": provider["id"]}
    except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as exc:
        raise AIProviderError(f"AI request failed for profile '{provider['id']}': {exc}") from exc


async def chat_completion(message: str, provider_id: str | None = None) -> dict[str, str]:
    return await _completion([{"role": "user", "content": message}], provider_id, 0.2)


async def agent_completion(messages: list[dict[str, str]], provider_id: str | None = None) -> dict[str, str]:
    """Run one bounded agent reasoning step using the selected authorized model."""
    return await _completion(messages, provider_id, 0.1, json_mode=True)
