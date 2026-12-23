"""SQLite persistence layer for MODX conversations."""
from __future__ import annotations

import os
import sqlite3
import uuid
from pathlib import Path


def _database_path() -> Path:
    configured = os.getenv("MODX_DATABASE_PATH", "./data/modx.sqlite3")
    path = Path(configured).expanduser()
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def _connect() -> sqlite3.Connection:
    connection = sqlite3.connect(_database_path())
    connection.row_factory = sqlite3.Row
    return connection


def init_db() -> None:
    with _connect() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS conversations (
                id TEXT PRIMARY KEY,
                user_message TEXT NOT NULL,
                assistant_message TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )


def save_conversation(user_message: str, assistant_message: str) -> str:
    conversation_id = str(uuid.uuid4())
    with _connect() as connection:
        connection.execute(
            """INSERT INTO conversations (id, user_message, assistant_message)
               VALUES (?, ?, ?)""",
            (conversation_id, user_message, assistant_message),
        )
    return conversation_id
