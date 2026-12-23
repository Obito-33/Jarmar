from __future__ import annotations

from backend import agent, static_analysis


def test_validate_project_checks_python_and_json_without_execution(tmp_path, monkeypatch):
    (tmp_path / "ok.py").write_text("value = 42\n", encoding="utf-8")
    (tmp_path / "config.json").write_text('{"enabled": true}', encoding="utf-8")
    (tmp_path / "bad.py").write_text("def broken(:\n", encoding="utf-8")
    (tmp_path / ".hidden.py").write_text("def hidden(:\n", encoding="utf-8")
    monkeypatch.setattr(static_analysis, "_root", lambda workspace_id: ({"id": workspace_id}, tmp_path))

    result = agent.validate_project("workspace")

    assert result["status"] == "failed"
    assert result["files_checked"] == 3
    assert result["error_count"] == 1
    assert result["errors"][0]["path"] == "bad.py"
    assert any(item["path"] == "bad.py" and item["code"] == "PY-SYNTAX" for item in result["diagnostics"])
    assert result["execution_performed"] is False


def test_validate_project_reports_success_for_valid_files(tmp_path, monkeypatch):
    (tmp_path / "main.py").write_text("print('not executed')\n", encoding="utf-8")
    (tmp_path / "settings.json").write_text('{"mode": "local"}', encoding="utf-8")
    monkeypatch.setattr(static_analysis, "_root", lambda workspace_id: ({"id": workspace_id}, tmp_path))

    result = agent.validate_project("workspace")

    assert result["status"] == "passed"
    assert result["files_checked"] == 2
    assert result["error_count"] == 0
    assert result["errors"] == []
    assert result["diagnostics"] == []
    assert result["execution_performed"] is False


def test_agent_validation_includes_web_and_script_sources(tmp_path, monkeypatch):
    (tmp_path / "index.html").write_text("<html><body><main><h1>Hello</body></html>", encoding="utf-8")
    (tmp_path / "site.css").write_text("main { color: red;", encoding="utf-8")
    (tmp_path / "app.js").write_text('const message = "unfinished;\n', encoding="utf-8")
    monkeypatch.setattr(static_analysis, "_root", lambda workspace_id: ({"id": workspace_id}, tmp_path))

    result = agent.validate_project("workspace")

    assert result["execution_performed"] is False
    assert {"index.html", "site.css", "app.js"} <= set(result["checked"])
    assert {item["code"] for item in result["diagnostics"]} >= {
        "HTML-UNCLOSED-TAG", "CSS-UNCLOSED-OPEN", "JS-UNTERMINATED-STRING"
    }
