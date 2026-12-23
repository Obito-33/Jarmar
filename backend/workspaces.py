"""Safe local workspace operations for MODX.

Only explicitly registered directories are accessible. Every requested path is
resolved and checked against its registered root to prevent traversal/symlink escape.
"""
from __future__ import annotations

import hashlib
import os
import re
import shutil
import tempfile
import uuid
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





def _backup_identity(relative_path: str) -> str:
    """Stable short identity for a workspace-relative path (not just its basename)."""
    return hashlib.sha256(relative_path.encode("utf-8")).hexdigest()[:12]


def _backup_dir(root: Path) -> Path:
    backup_dir = root / ".jarmar-backups"
    if backup_dir.is_symlink():
        raise WorkspaceError("Backup folder is not safe to access.")
    backup_dir.mkdir(exist_ok=True)
    if not backup_dir.is_dir():
        raise WorkspaceError("Backup folder is not safe to access.")
    try:
        backup_dir.resolve(strict=True).relative_to(root)
    except (OSError, ValueError) as exc:
        raise WorkspaceError("Backup folder is outside the workspace.") from exc
    return backup_dir


def _create_backup(root: Path, target: Path, relative_path: str) -> str:
    """Copy an existing file to a collision-resistant, path-specific backup."""
    backup_dir = _backup_dir(root)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    identity = _backup_identity(relative_path)
    backup_id = f"{stamp}-{identity}-{uuid.uuid4().hex[:8]}-{target.name}.bak"
    shutil.copy2(target, backup_dir / backup_id)
    return backup_id


def _atomic_write(target: Path, content: str) -> None:
    """Write beside the destination and atomically replace it after a full flush."""
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="", dir=target.parent,
            prefix=f".jarmar-{target.name}-", suffix=".tmp", delete=False,
        ) as handle:
            temporary = Path(handle.name)
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, target)
    except OSError:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
        raise


def list_backups(workspace_id: str, relative_path: str) -> list[dict[str, str]]:
    _, root, target = _target(workspace_id, relative_path)
    if not relative_path or not target.is_file():
        raise WorkspaceError("Open an existing file to view its backups.")
    backup_dir = root / ".jarmar-backups"
    if not backup_dir.exists():
        return []
    if backup_dir.is_symlink() or not backup_dir.is_dir():
        raise WorkspaceError("Backup folder is not safe to access.")
    identity = _backup_identity(target.relative_to(root).as_posix())
    pattern = re.compile(
        r"^(\d{8}T\d{12}Z)-" + re.escape(identity)
        + r"-[0-9a-f]{8}-" + re.escape(target.name) + r"\.bak$"
    )
    results: list[dict[str, str]] = []
    for item in backup_dir.iterdir():
        if not item.is_file() or item.is_symlink():
            continue
        match = pattern.fullmatch(item.name)
        if not match:
            continue
        try:
            item.resolve(strict=True).relative_to(backup_dir.resolve(strict=True))
        except (OSError, ValueError):
            continue
        results.append({"id": item.name, "created_at": match.group(1)})
    return sorted(results, key=lambda item: item["id"], reverse=True)[:30]


def restore_backup(workspace_id: str, relative_path: str, backup_id: str) -> dict[str, str]:
    _, root, target = _target(workspace_id, relative_path)
    if not relative_path or target == root or not target.parent.is_dir():
        raise WorkspaceError("Select a valid file in the registered workspace.")
    identity = _backup_identity(target.relative_to(root).as_posix())
    pattern = re.compile(
        r"^\d{8}T\d{12}Z-" + re.escape(identity)
        + r"-[0-9a-f]{8}-" + re.escape(target.name) + r"\.bak$"
    )
    if not pattern.fullmatch(backup_id):
        raise WorkspaceError("Backup identifier does not belong to this file.")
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
        _create_backup(root, target, target.relative_to(root).as_posix())
    try:
        _atomic_write(target, restored)
    except OSError as exc:
        raise WorkspaceError("Could not restore this backup safely.") from exc
    return {"path": target.relative_to(root).as_posix(), "restored": "true"}



def write_file(workspace_id: str, relative_path: str, content: str) -> dict[str, str]:
    item, root, target = _target(workspace_id, relative_path)
    if not relative_path or target == root or len(content.encode("utf-8")) > MAX_FILE_BYTES:
        raise WorkspaceError("Choose a file path and keep the content under 1 MB.")
    if target.exists() and not target.is_file():
        raise WorkspaceError("The selected path is not a file.")
    if not target.parent.exists() or not target.parent.is_dir():
        raise WorkspaceError("Parent folder must already exist.")
    existed = target.is_file()
    relative = target.relative_to(root).as_posix()
    backup_id = _create_backup(root, target, relative) if existed else None
    try:
        _atomic_write(target, content)
    except OSError as exc:
        raise WorkspaceError("Could not save this file safely.") from exc
    result = {
        "workspace_id": item["id"],
        "path": relative,
        "saved": "true",
        "backup_created": str(existed).lower(),
    }
    if backup_id:
        result["backup_id"] = backup_id
    return result
