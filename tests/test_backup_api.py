from fastapi.testclient import TestClient

from backend.api.main import app


def test_backup_endpoints_list_and_restore(tmp_path, monkeypatch):
    monkeypatch.setenv("MODX_DATABASE_PATH", str(tmp_path / "jarmar.sqlite3"))
    project = tmp_path / "project"
    project.mkdir()
    target = project / "app.py"
    target.write_text("new = True\n", encoding="utf-8")
    with TestClient(app) as client:
        created = client.post("/api/workspaces", json={"path": str(project)})
        workspace_id = created.json()["id"]
        saved = client.put(
            f"/api/workspaces/{workspace_id}/file",
            params={"path": "app.py"},
            json={"content": "newer = True\n"},
        )
        listing = client.get(f"/api/workspaces/{workspace_id}/backups", params={"path": "app.py"})
        backup_id = listing.json()[0]["id"]
        restored = client.post(
            f"/api/workspaces/{workspace_id}/restore",
            params={"path": "app.py"},
            json={"backup_id": backup_id},
        )

    assert saved.status_code == 200
    assert saved.json()["backup_created"] == "true"
    assert listing.status_code == 200
    assert listing.json()[0]["id"] == backup_id
    assert restored.status_code == 200
    assert target.read_text(encoding="utf-8") == "new = True\n"
