from __future__ import annotations

import json

from backend.ai.router import get_model_status


def test_multi_provider_status_never_exposes_api_keys(monkeypatch) -> None:
    monkeypatch.setenv("JARMAR_PROVIDERS_JSON", json.dumps([
        {"id": "local", "name": "Local", "base_url": "http://127.0.0.1:1234/v1", "model": "small-model", "api_key": ""},
        {"id": "cloud", "name": "Authorized API", "base_url": "https://api.example.test/v1", "model": "chat-model", "api_key": "secret-test-key"},
    ]))
    monkeypatch.setenv("JARMAR_DEFAULT_MODEL", "cloud")
    status = get_model_status()
    assert status["default_model_id"] == "cloud"
    assert len(status["providers"]) == 2
    assert "secret-test-key" not in str(status)
