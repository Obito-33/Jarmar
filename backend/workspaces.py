"""Safe local workspace operations for MODX.

Only explicitly registered directories are accessible. Every requested path is
resolved and checked against its registered root to prevent traversal/symlink escape.
"""
from __future__ import annotations

import os
from pathlib import Path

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
