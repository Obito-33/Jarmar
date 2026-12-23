from __future__ import annotations

from backend import agent


def test_validate_project_checks_python_and_json_without_execution(tmp_path, monkeypatch):
    (tmp_path / "ok.py").write_text("value = 42\n", encoding="utf-8")
    (tmp_path / "config.json").write_text('{"enabled": true}', encoding="utf-8")
    (tmp_path / "bad.py").write_text("def broken(:\n", encoding="utf-8")
    (tmp_path / ".hidden.py").write_text("def hidden(:\n", encoding="utf-8")
    monkeypatch.setattr(agent, "_root", lambda workspace_id: ({"id": workspace_id}, tmp_path))

    result = agent.validate_project("workspace")

    assert result["status"] == "failed"
    assert result["files_checked"] == 3
    assert {item["path"] for item in result["errors"]} == {"bad.py"}
    assert result["execution_performed"] is False


def test_validate_project_reports_success_for_valid_files(tmp_path, monkeypatch):
    (tmp_path / "main.py").write_text("print('not executed')\n", encoding="utf-8")
    (tmp_path / "settings.json").write_text('{"mode": "local"}', encoding="utf-8")
    monkeypatch.setattr(agent, "_root", lambda workspace_id: ({"id": workspace_id}, tmp_path))

    result = agent.validate_project("workspace")

    assert result["status"] == "passed"
    assert result["files_checked"] == 2
    assert result["errors"] == []
    assert result["execution_performed"] is False
