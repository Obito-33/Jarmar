from __future__ import annotations

from backend import workspaces


def test_backup_list_and_restore_preserves_current_version(tmp_path, monkeypatch):
    project = tmp_path / "project"
    project.mkdir()
    target = project / "app.py"
    target.write_text("new = True\n", encoding="utf-8")
    backup_dir = project / ".jarmar-backups"
    backup_dir.mkdir()
    backup_id = "20261223T123456123456Z-app.py.bak"
    (backup_dir / backup_id).write_text("old = True\n", encoding="utf-8")
    monkeypatch.setattr(workspaces, "_root", lambda workspace_id: ({"id": workspace_id}, project))

    backups = workspaces.list_backups("workspace", "app.py")
    assert backups == [{"id": backup_id, "created_at": "20261223T123456123456Z"}]

    result = workspaces.restore_backup("workspace", "app.py", backup_id)

    assert result["restored"] == "true"
    assert target.read_text(encoding="utf-8") == "old = True\n"
    assert len(list(backup_dir.glob("*-app.py.bak"))) == 2
    assert any(item.read_text(encoding="utf-8") == "new = True\n"
               for item in backup_dir.glob("*-app.py.bak"))


def test_restore_rejects_backup_identifier_for_another_file(tmp_path, monkeypatch):
    project = tmp_path / "project"
    project.mkdir()
    (project / "app.py").write_text("pass\n", encoding="utf-8")
    monkeypatch.setattr(workspaces, "_root", lambda workspace_id: ({"id": workspace_id}, project))

    try:
        workspaces.restore_backup("workspace", "app.py", "20261223T123456123456Z-secrets.txt.bak")
    except workspaces.WorkspaceError:
        pass
    else:
        raise AssertionError("Mismatched backup identifier should be rejected")
