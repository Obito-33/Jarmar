from fastapi.testclient import TestClient
from backend.api.main import app

def test_register_browse_read_and_save_workspace(tmp_path, monkeypatch):
    monkeypatch.setenv("MODX_DATABASE_PATH", str(tmp_path / "modx.sqlite3"))
    project = tmp_path / "project"; project.mkdir()
    (project / "hello.py").write_text("print('hello')", encoding="utf-8")
    with TestClient(app) as client:
        created = client.post("/api/workspaces", json={"name":"Demo","path":str(project)})
        assert created.status_code == 201
        wid = created.json()["id"]
        listing = client.get(f"/api/workspaces/{wid}/files")
        assert listing.status_code == 200
        assert listing.json()["entries"][0]["name"] == "hello.py"
        opened = client.get(f"/api/workspaces/{wid}/file", params={"path":"hello.py"})
        assert opened.json()["content"] == "print('hello')"
        saved = client.put(f"/api/workspaces/{wid}/file", params={"path":"hello.py"},
                           json={"content":"print('MODX')"})
        assert saved.status_code == 200
        assert saved.json()["backup_created"] == "true"
    assert (project / "hello.py").read_text(encoding="utf-8") == "print('MODX')"
    assert len(list((project / ".jarmar-backups").glob("*.bak"))) == 1

def test_workspace_rejects_path_traversal(tmp_path, monkeypatch):
    monkeypatch.setenv("MODX_DATABASE_PATH", str(tmp_path / "modx.sqlite3"))
    project=tmp_path/"project"; project.mkdir()
    (tmp_path/"secret.txt").write_text("private",encoding="utf-8")
    with TestClient(app) as client:
        wid=client.post("/api/workspaces",json={"path":str(project)}).json()["id"]
        response=client.get(f"/api/workspaces/{wid}/file",params={"path":"../secret.txt"})
    assert response.status_code == 400

def test_workspace_rejects_missing_folder(tmp_path, monkeypatch):
    monkeypatch.setenv("MODX_DATABASE_PATH", str(tmp_path / "modx.sqlite3"))
    with TestClient(app) as client:
        response=client.post("/api/workspaces",json={"path":str(tmp_path/"missing")})
    assert response.status_code == 400
