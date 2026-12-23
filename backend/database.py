"""SQLite persistence layer for JARMAR conversations, workspaces and agent history."""
from __future__ import annotations
import json, os, sqlite3, uuid
from pathlib import Path

def _database_path() -> Path:
    path = Path(os.getenv("MODX_DATABASE_PATH", "./data/jarmar.sqlite3")).expanduser()
    path.parent.mkdir(parents=True, exist_ok=True)
    return path

def _connect() -> sqlite3.Connection:
    connection = sqlite3.connect(_database_path())
    connection.row_factory = sqlite3.Row
    return connection

def init_db() -> None:
    with _connect() as connection:
        connection.execute("""CREATE TABLE IF NOT EXISTS conversations (
            id TEXT PRIMARY KEY, user_message TEXT NOT NULL, assistant_message TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
        connection.execute("""CREATE TABLE IF NOT EXISTS workspaces (
            id TEXT PRIMARY KEY, name TEXT NOT NULL, path TEXT NOT NULL UNIQUE,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
        connection.execute("""CREATE TABLE IF NOT EXISTS agent_runs (
            id TEXT PRIMARY KEY, workspace_id TEXT NOT NULL, task TEXT NOT NULL,
            status TEXT NOT NULL, final TEXT NOT NULL, steps_json TEXT NOT NULL,
            model TEXT, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""")

def save_conversation(user_message: str, assistant_message: str) -> str:
    conversation_id = str(uuid.uuid4())
    with _connect() as connection:
        connection.execute("INSERT INTO conversations (id,user_message,assistant_message) VALUES (?,?,?)",
                           (conversation_id, user_message, assistant_message))
    return conversation_id

def add_workspace(name: str, path: str) -> dict[str, str]:
    workspace_id = str(uuid.uuid4())
    with _connect() as connection:
        connection.execute("INSERT INTO workspaces (id,name,path) VALUES (?,?,?) "
                           "ON CONFLICT(path) DO UPDATE SET name=excluded.name",
                           (workspace_id, name, path))
        row = connection.execute("SELECT id,name,path FROM workspaces WHERE path=?", (path,)).fetchone()
    return dict(row)

def list_workspaces() -> list[dict[str, str]]:
    with _connect() as connection:
        rows = connection.execute("SELECT id,name,path FROM workspaces ORDER BY created_at DESC").fetchall()
    return [dict(row) for row in rows]

def get_workspace(workspace_id: str) -> dict[str, str] | None:
    with _connect() as connection:
        row = connection.execute("SELECT id,name,path FROM workspaces WHERE id=?", (workspace_id,)).fetchone()
    return dict(row) if row else None


def save_agent_run(workspace_id: str, task: str, result: dict) -> str:
    run_id = str(uuid.uuid4())
    with _connect() as connection:
        connection.execute(
            "INSERT INTO agent_runs (id,workspace_id,task,status,final,steps_json,model) VALUES (?,?,?,?,?,?,?)",
            (run_id, workspace_id, task, str(result.get("status", "unknown")),
             str(result.get("final", "")), json.dumps(result.get("steps", []), ensure_ascii=False),
             result.get("model")),
        )
    return run_id


def list_agent_runs(limit: int = 30) -> list[dict[str, object]]:
    with _connect() as connection:
        rows = connection.execute(
            "SELECT id,workspace_id,task,status,final,steps_json,model,created_at "
            "FROM agent_runs ORDER BY created_at DESC LIMIT ?", (max(1, min(limit, 100)),)
        ).fetchall()
    result = []
    for row in rows:
        item = dict(row)
        item["steps"] = json.loads(item.pop("steps_json"))
        result.append(item)
    return result
