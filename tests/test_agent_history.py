from __future__ import annotations

import sqlite3

from backend import database


def test_agent_history_is_persisted_and_limited(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("MODX_DATABASE_PATH", str(tmp_path / "jarmar-test.sqlite3"))
    database.init_db()
    run_id = database.save_agent_run(
        "workspace-1",
        "Inspect project and fix startup issue",
        {"status": "completed", "final": "Fixed startup issue", "steps": [{"tool": "read_file", "status": "ok"}], "model": "test-model"},
    )
    rows = database.list_agent_runs(1)
    assert rows[0]["id"] == run_id
    assert rows[0]["task"] == "Inspect project and fix startup issue"
    assert rows[0]["steps"][0]["tool"] == "read_file"
