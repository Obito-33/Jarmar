"""Bounded one-shot agent for explicitly registered local workspaces."""
from __future__ import annotations

import json
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from backend.ai.router import AIProviderError, agent_completion
from backend.github import GitHubInspectionError, inspect_public_repository
from backend.languages import list_languages
from backend.workspaces import (
    IGNORED_NAMES, MAX_FILE_BYTES, WorkspaceError, _root,
    list_files, read_file, write_file,
)

MAX_STEPS = 12
BLOCKED = {".env", ".env.local", ".env.production", "id_rsa", "id_ed25519"}
SYSTEM = """You are JARMAR, an autonomous coding agent. Complete the user's goal in one run.
Do not ask routine questions. Use sensible defaults and complete all safe steps.
Return exactly one JSON object per turn. Include a concise "plan" array in your first response.
Available tool calls:
{"tool":"list_files","args":{"path":""}}
{"tool":"read_file","args":{"path":"relative/file"}}
{"tool":"search_files","args":{"query":"text"}}
{"tool":"inspect_github","args":{"repository":"owner/repository","branch":"optional-branch"}}
{"tool":"write_file","args":{"path":"relative/file","content":"complete UTF-8 content"}}
{"tool":"validate_project","args":{}}
Run only detected fixed project checks; never install dependencies.
When finished return {"final":"result","summary":["completed item"]}.
Work only inside the registered workspace. Never read credentials or hidden folders.
Never delete files, run shell commands, install packages, publish/deploy, send external messages,
or access arbitrary network resources. No malware, credential theft, surveillance, or security
bypasses. Read an existing file before changing it. GitHub inspection is public and read-only.
The runtime creates a timestamped backup before replacing files. Keep files <= 1 MB.
"""


def safe_path(value: str) -> str:
    value = str(value or "").replace("\\", "/").strip()
    parts = Path(value).parts
    if not value or Path(value).is_absolute() or any(part in {"..", "."} for part in parts):
        raise WorkspaceError("Use a normal relative path inside the workspace.")
    if any(part.startswith(".") or part in IGNORED_NAMES for part in parts):
        raise WorkspaceError("Hidden and generated paths are blocked.")
    if Path(value).name.lower() in BLOCKED:
        raise WorkspaceError("Credential files are blocked.")
    return value


def search_files(workspace_id: str, query: str) -> dict[str, Any]:
    root = _root(workspace_id)[1]
    needle = query.casefold().strip()
    if not needle:
        raise WorkspaceError("Search query cannot be empty.")
    found: list[dict[str, object]] = []
    scanned = 0
    for file in root.rglob("*"):
        if len(found) >= 30 or scanned >= 1200:
            break
        relative = file.relative_to(root)
        if not file.is_file() or any(part.startswith(".") or part in IGNORED_NAMES for part in relative.parts):
            continue
        try:
            file.resolve(strict=True).relative_to(root)
        except (OSError, ValueError):
            continue
        if file.name.lower() in BLOCKED or file.stat().st_size > 200000:
            continue
        scanned += 1
        try:
            lines = file.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeDecodeError):
            continue
        for number, line in enumerate(lines, 1):
            if needle in line.casefold():
                found.append({"path": relative.as_posix(), "line": number, "text": line[:300]})
                if len(found) >= 30:
                    break
    return {"matches": found, "files_scanned": scanned}


def parse_json(raw: str) -> dict[str, Any]:
    value = raw.strip()
    if value.startswith("```"):
        value = re.sub(r"^```(?:json)?\s*|\s*```$", "", value, flags=re.I)
    try:
        result = json.loads(value)
    except json.JSONDecodeError as exc:
        raise AIProviderError("Model returned invalid agent JSON; retry.") from exc
    if not isinstance(result, dict):
        raise AIProviderError("Model returned an invalid agent instruction.")
    return result



def validate_project(workspace_id: str) -> dict[str, Any]:
    """Perform non-executing Python and JSON syntax checks in the registered workspace."""
    _, root = _root(workspace_id)
    checked: list[str] = []
    errors: list[dict[str, str]] = []
    for file in root.rglob("*"):
        if len(checked) + len(errors) >= 500:
            break
        relative = file.relative_to(root)
        if not file.is_file() or any(part.startswith(".") or part in IGNORED_NAMES for part in relative.parts):
            continue
        try:
            file.resolve(strict=True).relative_to(root)
        except (OSError, ValueError):
            continue
        try:
            if file.stat().st_size > MAX_FILE_BYTES:
                continue
        except OSError:
            continue
        suffix = file.suffix.lower()
        if suffix == ".py":
            try:
                source = file.read_text(encoding="utf-8")
                compile(source, str(relative), "exec", dont_inherit=True)
                checked.append(relative.as_posix())
            except (OSError, UnicodeDecodeError, SyntaxError) as exc:
                errors.append({"path": relative.as_posix(), "error": str(exc)[:500]})
        elif suffix == ".json":
            try:
                json.loads(file.read_text(encoding="utf-8"))
                checked.append(relative.as_posix())
            except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
                errors.append({"path": relative.as_posix(), "error": str(exc)[:500]})
    return {
        "status": "passed" if not errors else "failed",
        "files_checked": len(checked) + len(errors),
        "checked": checked[:100],
        "errors": errors[:100],
        "execution_performed": False,
    }


async def run_task(
    workspace_id: str, task: str, provider_id: str | None = None
) -> dict[str, Any]:
    if not task.strip():
        raise ValueError("Task cannot be empty.")
    _root(workspace_id)
    messages = [
        {"role": "system", "content": SYSTEM + "\n\nPROGRAMMING LANGUAGE INTELLIGENCE:\n" + json.dumps(list_languages(), ensure_ascii=False) + "\nUnderstand Tamil, Tanglish, and English when supported by the selected model. Detect language using manifests and source, not extensions alone. Produce idiomatic beginner-to-advanced code, explain assumptions, review edge cases, and select project-native checks. Check toolchain availability before claiming execution. Never install tools or run arbitrary commands; disclose unavailable toolchains and tests not run."},
        {"role": "user", "content": f"Goal: {task.strip()[:12000]}\nInspect the project and complete the goal."},
    ]
    log: list[dict[str, str]] = []
    plan: list[str] = []
    for step in range(1, MAX_STEPS + 1):
        response = await agent_completion(messages, provider_id)
        decision = parse_json(response["reply"])
        if not plan and isinstance(decision.get("plan"), list):
            plan = [str(item)[:240] for item in decision["plan"][:10]]
        tool = decision.get("tool")
        if not tool:
            return {
                "status": "completed",
                "final": str(decision.get("final", "Task finished.")),
                "plan": plan,
                "summary": decision.get("summary", []),
                "steps": log,
                "model": response["model"],
            }
        args = decision.get("args") if isinstance(decision.get("args"), dict) else {}
        try:
            if tool == "list_files":
                result = list_files(workspace_id, str(args.get("path", "")))
            elif tool == "read_file":
                path = safe_path(args.get("path", ""))
                result = read_file(workspace_id, path)
                result["content"] = result["content"][:MAX_FILE_BYTES]
            elif tool == "search_files":
                result = search_files(workspace_id, str(args.get("query", "")))
            elif tool == "inspect_github":
                result = await inspect_public_repository(str(args.get("repository", "")), str(args.get("branch", "")) or None)
            elif tool == "validate_project":
                result = validate_project(workspace_id)
            elif tool == "write_file":
                path = safe_path(args.get("path", ""))
                content = args.get("content")
                if not isinstance(content, str) or len(content.encode("utf-8")) > MAX_FILE_BYTES:
                    raise WorkspaceError("File must be text and no larger than 1 MB.")
                root = _root(workspace_id)[1]
                target = (root / path).resolve(strict=False)
                target.relative_to(root)
                existed = target.is_file()
                if existed:
                    backup_dir = root / ".jarmar-backups"
                    backup_dir.mkdir(exist_ok=True)
                    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
                    shutil.copy2(target, backup_dir / f"{stamp}-{target.name}.bak")
                result = write_file(workspace_id, path, content)
                result["backup_created"] = str(existed).lower()
            else:
                raise WorkspaceError(
                    "Unknown tool. Available: list_files, read_file, search_files, "
                    "inspect_github, write_file, validate_project."
                )
        except (WorkspaceError, GitHubInspectionError, OSError, ValueError) as exc:
            result = {"error": str(exc)}
        log.append({
            "step": str(step),
            "tool": str(tool),
            "status": "blocked" if "error" in result else "ok",
        })
        messages.extend([
            {"role": "assistant", "content": json.dumps(decision, ensure_ascii=False)},
            {"role": "user", "content": "Tool result: " + json.dumps(result, ensure_ascii=False)[:12000]
             + "\\nContinue the original goal or return final JSON."},
        ])
    return {
        "status": "step_limit",
        "final": "Stopped at the safe 12-step limit; review progress and run a follow-up task.",
        "plan": plan,
        "summary": [],
        "steps": log,
        "model": response.get("model", "unknown"),
    }
