from fastapi.testclient import TestClient

from backend.api.main import app


def test_health_endpoint(tmp_path, monkeypatch):
    monkeypatch.setenv("MODX_DATABASE_PATH", str(tmp_path / "test.sqlite3"))
    with TestClient(app) as client:
        response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_model_status_does_not_expose_api_key(monkeypatch):
    monkeypatch.setenv("MODX_API_BASE_URL", "http://127.0.0.1:1234/v1")
    monkeypatch.setenv("MODX_API_KEY", "test-secret")
    monkeypatch.setenv("MODX_MODEL", "test-model")
    with TestClient(app) as client:
        response = client.get("/api/models")
    assert response.status_code == 200
    assert response.json()["configured"] is True
    assert "test-secret" not in response.text


def test_chat_returns_clear_error_when_provider_is_unconfigured(tmp_path, monkeypatch):
    monkeypatch.setenv("MODX_DATABASE_PATH", str(tmp_path / "test.sqlite3"))
    monkeypatch.delenv("MODX_API_BASE_URL", raising=False)
    monkeypatch.delenv("MODX_MODEL", raising=False)
    with TestClient(app) as client:
        response = client.post("/api/chat", json={"message": "Hello MODX"})
    assert response.status_code == 503
