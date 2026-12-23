from fastapi.testclient import TestClient

from backend.api.main import app


def test_workspace_static_validation_endpoint(tmp_path, monkeypatch):
    monkeypatch.setenv("MODX_DATABASE_PATH", str(tmp_path / "jarmar.sqlite3"))
    project = tmp_path / "project"
    project.mkdir()
    (project / "good.py").write_text("answer = 42\n", encoding="utf-8")
    (project / "bad.json").write_text('{"broken": }', encoding="utf-8")

    with TestClient(app) as client:
        created = client.post("/api/workspaces", json={"path": str(project)})
        workspace_id = created.json()["id"]
        response = client.get(f"/api/workspaces/{workspace_id}/validate")

    assert response.status_code == 200
    result = response.json()
    assert result["status"] == "failed"
    assert result["files_checked"] == 2
    assert result["execution_performed"] is False
    assert result["errors"][0]["path"] == "bad.json"
