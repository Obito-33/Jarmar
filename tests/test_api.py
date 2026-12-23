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


def test_language_catalogue_and_detection_endpoints():
    with TestClient(app) as client:
        catalogue = client.get("/api/languages")
        detected = client.post("/api/languages/detect", json={
            "paths": ["src/main.py", "web/App.tsx", "database/schema.sql"]
        })
        detail = client.get("/api/languages/rust")
    assert catalogue.status_code == 200
    assert catalogue.json()["count"] == 26
    assert detected.status_code == 200
    assert {item["id"] for item in detected.json()["detected"]} == {
        "python", "typescript", "sql"
    }
    assert detail.status_code == 200
    assert detail.json()["name"] == "Rust"


def test_language_toolchain_and_manifest_detection_endpoints():
    with TestClient(app) as client:
        checked = client.get("/api/languages/toolchains")
        selected = client.post("/api/languages/toolchains/check", json={"language_ids": ["python", "rust"]})
        invalid = client.post("/api/languages/toolchains/check", json={"language_ids": ["made-up"]})
        detected = client.post("/api/languages/detect", json={
            "paths": ["Cargo.toml", "src/main.rs", "package.json", "tsconfig.json"]
        })
    assert checked.status_code == 200
    assert len(checked.json()["languages"]) == 26
    assert selected.status_code == 200
    assert [item["id"] for item in selected.json()["languages"]] == ["python", "rust"]
    assert invalid.status_code == 422
    assert {"rust", "javascript", "typescript"} <= {
        item["id"] for item in detected.json()["detected"]
    }


def test_language_server_discovery_endpoints():
    with TestClient(app) as client:
        all_servers = client.get("/api/languages/servers")
        selected = client.post("/api/languages/servers/check", json={"language_ids": ["python", "rust"]})
        invalid = client.post("/api/languages/servers/check", json={"language_ids": ["made-up"]})
    assert all_servers.status_code == 200
    assert len(all_servers.json()["languages"]) == 26
    assert selected.status_code == 200
    assert [item["id"] for item in selected.json()["languages"]] == ["python", "rust"]
    assert invalid.status_code == 422


def test_fixed_toolchain_version_probe_endpoint():
    with TestClient(app) as client:
        response = client.post("/api/languages/toolchains/probe", json={"language_ids": ["python"]})
        invalid = client.post("/api/languages/toolchains/probe", json={"language_ids": ["not-a-language"]})
    assert response.status_code == 200
    result = response.json()["languages"][0]
    assert result["id"] == "python"
    assert result["status"] in {"ok", "nonzero_exit", "timeout", "launch_error"}
    assert invalid.status_code == 422


def test_toolchain_probe_uses_no_shell(monkeypatch):
    from backend import toolchain_probe

    calls = []
    class Result:
        returncode = 0
        stdout = "Python 3.test"
        stderr = ""
    monkeypatch.setattr(toolchain_probe.shutil, "which", lambda name: "/safe/" + name)
    monkeypatch.setattr(toolchain_probe.subprocess, "run", lambda *args, **kwargs: (calls.append((args, kwargs)) or Result()))
    result = toolchain_probe.probe_toolchains(["python"])
    assert result["languages"][0]["status"] == "ok"
    assert calls[0][1]["shell"] is False
    assert calls[0][0][0] == [toolchain_probe.sys.executable, "--version"]


def test_language_analyzer_discovery_endpoints():
    with TestClient(app) as client:
        all_tools = client.get("/api/languages/analyzers")
        selected = client.post("/api/languages/analyzers/check", json={"language_ids": ["python", "rust"]})
        invalid = client.post("/api/languages/analyzers/check", json={"language_ids": ["made-up"]})
    assert all_tools.status_code == 200
    assert all_tools.json()["language_count"] == 26
    assert all_tools.json()["check_type"].startswith("PATH lookup only")
    assert selected.status_code == 200
    assert [item["id"] for item in selected.json()["languages"]] == ["python", "rust"]
    assert invalid.status_code == 422


def test_workspace_static_analysis_is_non_executing(tmp_path, monkeypatch):
    monkeypatch.setenv("MODX_DATABASE_PATH", str(tmp_path / "analysis.sqlite3"))
    project = tmp_path / "project"
    project.mkdir()
    (project / "good.py").write_text("def hello():\n    return 'ok'\n", encoding="utf-8")
    (project / "warnings.py").write_text("def bad(value=[]):\n    try:\n        eval('1 + 1')\n    except:\n        pass\n", encoding="utf-8")
    (project / "broken.json").write_text("{bad json}", encoding="utf-8")
    with TestClient(app) as client:
        workspace = client.post("/api/workspaces", json={"path": str(project)}).json()
        result = client.get(f"/api/workspaces/{workspace['id']}/analyze")
    assert result.status_code == 200
    data = result.json()
    assert data["execution_performed"] is False
    assert data["warnings"] >= 3
    assert data["errors"] == 1
    codes = {item["code"] for item in data["diagnostics"]}
    assert {"PY-MUTABLE-DEFAULT", "PY-DYNAMIC-CODE", "PY-BARE-EXCEPT", "JSON-SYNTAX"} <= codes
    bare_except = next(item for item in data["diagnostics"] if item["code"] == "PY-BARE-EXCEPT")
    assert bare_except["preview"] == {"before": "except:", "after": "except Exception:"}
    assert bare_except["fix_suggestion"]
    assert data["fix_preview_count"] == 1
    assert data["automatic_fixes_applied"] == 0


def test_workspace_static_analysis_checks_html_and_css_without_execution(tmp_path, monkeypatch):
    monkeypatch.setenv("MODX_DATABASE_PATH", str(tmp_path / "web-analysis.sqlite3"))
    project = tmp_path / "web-project"
    project.mkdir()
    (project / "index.html").write_text(
        "<html><body><main><h1>Hello</body></html>", encoding="utf-8"
    )
    (project / "site.css").write_text(
        "main { color: red; padding: calc(1rem + 2px);", encoding="utf-8"
    )
    with TestClient(app) as client:
        workspace = client.post("/api/workspaces", json={"path": str(project)}).json()
        response = client.get(f"/api/workspaces/{workspace['id']}/analyze")
    assert response.status_code == 200
    data = response.json()
    assert data["execution_performed"] is False
    assert {"index.html", "site.css"} <= set(data["checked"])
    codes = {item["code"] for item in data["diagnostics"]}
    assert "HTML-UNCLOSED-TAG" in codes
    assert "CSS-UNCLOSED-OPEN" in codes
    assert data["automatic_fixes_applied"] == 0


def test_css_scanner_ignores_delimiters_inside_comments_and_strings():
    from backend.web_static_analysis import analyze_css

    findings = analyze_css(
        '/* } ] ) */ .card { content: "}"; width: calc(100% - 2px); }',
        "site.css",
    )
    assert findings == []


def test_workspace_static_analysis_checks_javascript_and_typescript(tmp_path, monkeypatch):
    monkeypatch.setenv("MODX_DATABASE_PATH", str(tmp_path / "script-analysis.sqlite3"))
    project = tmp_path / "script-project"
    project.mkdir()
    (project / "good.ts").write_text(
        'const message = "brace } in string"; // } ignored\n'
        'export function greet(name: string) { return `hello ${name}`; }\n',
        encoding="utf-8",
    )
    (project / "broken.jsx").write_text(
        'function App() { return <div>broken</div>; // comment\n'
        'const value = "unfinished;\n',
        encoding="utf-8",
    )
    with TestClient(app) as client:
        workspace = client.post("/api/workspaces", json={"path": str(project)}).json()
        response = client.get(f"/api/workspaces/{workspace['id']}/analyze")
    assert response.status_code == 200
    data = response.json()
    assert data["execution_performed"] is False
    assert {"good.ts", "broken.jsx"} <= set(data["checked"])
    codes = {item["code"] for item in data["diagnostics"]}
    assert "JS-UNTERMINATED-STRING" in codes
    assert "JS-UNCLOSED-OPEN" in codes
    assert data["automatic_fixes_applied"] == 0


def test_javascript_scanner_ignores_delimiters_inside_comments_and_strings():
    from backend.script_static_analysis import analyze_javascript

    findings = analyze_javascript(
        'const text = " } ] ) "; /* } ] ) */ function run() { return `ok`; } // }\n',
        "app.js",
    )
    assert findings == []


def test_api_rejects_untrusted_host_header():
    with TestClient(app) as client:
        response = client.get("/api/health", headers={"host": "attacker.example"})
    assert response.status_code == 403


def test_api_rejects_cross_origin_write_requests(tmp_path, monkeypatch):
    monkeypatch.setenv("MODX_DATABASE_PATH", str(tmp_path / "origin.sqlite3"))
    with TestClient(app) as client:
        response = client.post(
            "/api/workspaces",
            headers={"origin": "https://attacker.example"},
            json={"path": str(tmp_path)},
        )
    assert response.status_code == 403
