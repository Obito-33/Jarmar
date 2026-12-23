from __future__ import annotations

from backend import workspaces


def test_editor_save_creates_path_specific_backup(tmp_path, monkeypatch):
    project = tmp_path / "project"
    project.mkdir()
    nested = project / "src"
    nested.mkdir()
    target = nested / "app.py"
    target.write_text("old = True\n", encoding="utf-8")
    monkeypatch.setattr(workspaces, "_root", lambda workspace_id: ({"id": workspace_id}, project))
    result = workspaces.write_file("workspace", "src/app.py", "new = True\n")
    assert result["backup_created"] == "true"
    assert target.read_text(encoding="utf-8") == "new = True\n"
    backups = workspaces.list_backups("workspace", "src/app.py")
    assert len(backups) == 1
    assert (project / ".jarmar-backups" / backups[0]["id"]).read_text(encoding="utf-8") == "old = True\n"


def test_same_basename_in_different_directories_has_separate_backup_history(tmp_path, monkeypatch):
    project = tmp_path / "project"
    (project / "one").mkdir(parents=True)
    (project / "two").mkdir()
    (project / "one" / "app.py").write_text("one old\n", encoding="utf-8")
    (project / "two" / "app.py").write_text("two old\n", encoding="utf-8")
    monkeypatch.setattr(workspaces, "_root", lambda workspace_id: ({"id": workspace_id}, project))
    workspaces.write_file("workspace", "one/app.py", "one new\n")
    workspaces.write_file("workspace", "two/app.py", "two new\n")
    one = workspaces.list_backups("workspace", "one/app.py")
    two = workspaces.list_backups("workspace", "two/app.py")
    assert len(one) == len(two) == 1
    assert one[0]["id"] != two[0]["id"]
    backup_dir = project / ".jarmar-backups"
    assert (backup_dir / one[0]["id"]).read_text(encoding="utf-8") == "one old\n"
    assert (backup_dir / two[0]["id"]).read_text(encoding="utf-8") == "two old\n"


def test_backup_list_and_restore_preserves_current_version(tmp_path, monkeypatch):
    project = tmp_path / "project"
    project.mkdir()
    target = project / "app.py"
    target.write_text("old = True\n", encoding="utf-8")
    monkeypatch.setattr(workspaces, "_root", lambda workspace_id: ({"id": workspace_id}, project))
    workspaces.write_file("workspace", "app.py", "new = True\n")
    backups = workspaces.list_backups("workspace", "app.py")
    assert len(backups) == 1
    result = workspaces.restore_backup("workspace", "app.py", backups[0]["id"])
    assert result["restored"] == "true"
    assert target.read_text(encoding="utf-8") == "old = True\n"
    restored_history = workspaces.list_backups("workspace", "app.py")
    assert len(restored_history) == 2
    assert any((project / ".jarmar-backups" / item["id"]).read_text(encoding="utf-8") == "new = True\n" for item in restored_history)


def test_restore_rejects_backup_identifier_for_another_file(tmp_path, monkeypatch):
    project = tmp_path / "project"
    project.mkdir()
    (project / "app.py").write_text("pass\n", encoding="utf-8")
    (project / "secrets.txt").write_text("private\n", encoding="utf-8")
    monkeypatch.setattr(workspaces, "_root", lambda workspace_id: ({"id": workspace_id}, project))
    workspaces.write_file("workspace", "secrets.txt", "changed\n")
    foreign_backup = workspaces.list_backups("workspace", "secrets.txt")[0]["id"]
    try:
        workspaces.restore_backup("workspace", "app.py", foreign_backup)
    except workspaces.WorkspaceError:
        pass
    else:
        raise AssertionError("Mismatched backup identifier should be rejected")
