"""Safe local workspace operations for MODX.

Only explicitly registered directories are accessible. Every requested path is
resolved and checked against its registered root to prevent traversal/symlink escape.
"""
from __future__ import annotations

import os
import re
import shutil
from pathlib import Path
from datetime import datetime, timezone

from backend.database import add_workspace, get_workspace, list_workspaces

MAX_FILE_BYTES = 1_000_000
IGNORED_NAMES = {".git", ".venv", "venv", "node_modules", "__pycache__", ".idea", ".next", "dist", "build"}


class WorkspaceError(ValueError):
    """A workspace operation is invalid or outside its registered root."""


def register(path_value: str, name: str | None = None) -> dict[str, str]:
    raw = Path(path_value).expanduser()
    if not raw.is_absolute():
        raise WorkspaceError("Choose an absolute folder path on this computer.")
    try:
        root = raw.resolve(strict=True)
    except (OSError, RuntimeError) as exc:
        raise WorkspaceError("That folder does not exist or cannot be accessed.") from exc
    if not root.is_dir():
        raise WorkspaceError("The selected path must be a folder.")
    label = (name or root.name or "Workspace").strip()[:80]
    if not label:
        raise WorkspaceError("Workspace name cannot be empty.")
    return add_workspace(label, str(root))


def _root(workspace_id: str) -> tuple[dict[str, str], Path]:
    item = get_workspace(workspace_id)
    if not item:
        raise WorkspaceError("Workspace not found. Register the folder first.")
    try:
        root = Path(item["path"]).resolve(strict=True)
    except (OSError, RuntimeError) as exc:
        raise WorkspaceError("Workspace folder is no longer available.") from exc
    if not root.is_dir():
        raise WorkspaceError("Workspace folder is no longer available.")
    return item, root


def _target(workspace_id: str, relative_path: str = "") -> tuple[dict[str, str], Path, Path]:
    item, root = _root(workspace_id)
    relative = Path(relative_path or ".")
    if relative.is_absolute() or any(part == ".." for part in relative.parts):
        raise WorkspaceError("Path must stay inside the selected workspace.")
    candidate = root / relative
    try:
        resolved = candidate.resolve(strict=False)
        resolved.relative_to(root)
    except (OSError, RuntimeError, ValueError) as exc:
        raise WorkspaceError("Path is outside the selected workspace.") from exc
    return item, root, resolved


def list_files(workspace_id: str, relative_path: str = "") -> dict[str, object]:
    item, root, folder = _target(workspace_id, relative_path)
    if not folder.exists() or not folder.is_dir():
        raise WorkspaceError("Folder not found.")
    entries = []
    try:
        children = sorted(folder.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
        for child in children:
            if child.name in IGNORED_NAMES or child.name.startswith("."):
                continue
            try:
                resolved = child.resolve(strict=True)
                resolved.relative_to(root)
                is_dir = resolved.is_dir()
                if not is_dir and not resolved.is_file():
                    continue
                entries.append({"name": child.name, "path": child.relative_to(root).as_posix(),
                                "kind": "directory" if is_dir else "file"})
            except (OSError, RuntimeError, ValueError):
                continue
    except OSError as exc:
        raise WorkspaceError("Could not read this folder.") from exc
    return {"workspace": item, "path": folder.relative_to(root).as_posix() if folder != root else "",
            "entries": entries[:500]}


def read_file(workspace_id: str, relative_path: str) -> dict[str, str]:
    item, root, target = _target(workspace_id, relative_path)
    if not relative_path or not target.is_file():
        raise WorkspaceError("Select a file to open.")
    try:
        if target.stat().st_size > MAX_FILE_BYTES:
            raise WorkspaceError("File is larger than the 1 MB editor limit.")
        content = target.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise WorkspaceError("This file is not UTF-8 text and cannot be opened in the editor.") from exc
    except OSError as exc:
        raise WorkspaceError("Could not read this file.") from exc
    return {"workspace_id": item["id"], "path": target.relative_to(root).as_posix(), "content": content}




def list_backups(workspace_id: str, relative_path: str) -> list[dict[str, str]]:
    _, root, target = _target(workspace_id, relative_path)
    if not relative_path or not target.is_file():
        raise WorkspaceError("Open an existing file to view its backups.")
    backup_dir = root / ".jarmar-backups"
    if not backup_dir.exists():
        return []
    if backup_dir.is_symlink() or not backup_dir.is_dir():
        raise WorkspaceError("Backup folder is not safe to access.")
    suffix = f"-{target.name}.bak"
    results: list[dict[str, str]] = []
    for item in backup_dir.iterdir():
        if not item.is_file() or item.is_symlink() or not item.name.endswith(suffix):
            continue
        if not re.fullmatch(r"\d{8}T\d{12}Z-" + re.escape(target.name) + r"\.bak", item.name):
            continue
        try:
            item.resolve(strict=True).relative_to(backup_dir.resolve(strict=True))
        except (OSError, ValueError):
            continue
        results.append({"id": item.name, "created_at": item.name[:21]})
    return sorted(results, key=lambda item: item["id"], reverse=True)[:30]


def restore_backup(workspace_id: str, relative_path: str, backup_id: str) -> dict[str, str]:
    _, root, target = _target(workspace_id, relative_path)
    if not relative_path or target == root or not target.parent.is_dir():
        raise WorkspaceError("Select a valid file in the registered workspace.")
    if not re.fullmatch(r"\d{8}T\d{12}Z-" + re.escape(target.name) + r"\.bak", backup_id):
        raise WorkspaceError("Invalid backup identifier.")
    backup_dir = root / ".jarmar-backups"
    if backup_dir.is_symlink() or not backup_dir.is_dir():
        raise WorkspaceError("Backup folder is missing or not safe to access.")
    backup = backup_dir / backup_id
    try:
        backup_dir.resolve(strict=True).relative_to(root)
        backup.resolve(strict=True).relative_to(backup_dir.resolve(strict=True))
    except (OSError, ValueError) as exc:
        raise WorkspaceError("Backup not found or outside the backup folder.") from exc
    if backup.is_symlink() or not backup.is_file() or backup.stat().st_size > MAX_FILE_BYTES:
        raise WorkspaceError("Backup is not a supported text file.")
    try:
        restored = backup.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise WorkspaceError("Backup is not readable UTF-8 text.") from exc
    if target.exists():
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        backup_dir.mkdir(exist_ok=True)
        shutil.copy2(target, backup_dir / f"{stamp}-{target.name}.bak")
    target.write_text(restored, encoding="utf-8")
    return {"path": target.relative_to(root).as_posix(), "restored": "true"}


def write_file(workspace_id: str, relative_path: str, content: str) -> dict[str, str]:
    item, root, target = _target(workspace_id, relative_path)
    if not relative_path or target == root or len(content.encode("utf-8")) > MAX_FILE_BYTES:
        raise WorkspaceError("Choose a file path and keep the content under 1 MB.")
    if target.exists() and not target.is_file():
        raise WorkspaceError("The selected path is not a file.")
    if not target.parent.exists() or not target.parent.is_dir():
        raise WorkspaceError("Parent folder must already exist.")
    try:
        target.write_text(content, encoding="utf-8")
    except OSError as exc:
        raise WorkspaceError("Could not save this file.") from exc
    return {"workspace_id": item["id"], "path": target.relative_to(root).as_posix(), "saved": "true"}
