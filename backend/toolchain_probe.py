"""Bounded, allow-listed compiler/tool version probes.

Only fixed executables and fixed version arguments are invoked. No shell, project
scripts, package managers' install commands, or source files are executed.
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from datetime import datetime, timezone
from typing import Any

from backend.languages import LANGUAGES

# Deliberately small allow-list: one representative tool per language where
# practical. Arguments are constants and are never accepted from API callers.
PROBES: dict[str, tuple[str, tuple[str, ...]]] = {
    "python": ("python", ("--version",)),
    "c": ("gcc", ("--version",)),
    "cpp": ("g++", ("--version",)),
    "java": ("java", ("-version",)),
    "csharp": ("dotnet", ("--version",)),
    "javascript": ("node", ("--version",)),
    "typescript": ("tsc", ("--version",)),
    "r": ("R", ("--version",)),
    "sql": ("sqlite3", ("--version",)),
    "rust": ("rustc", ("--version",)),
    "php": ("php", ("--version",)),
    "visual-basic": ("dotnet", ("--version",)),
    "go": ("go", ("version",)),
    "swift": ("swift", ("--version",)),
    "kotlin": ("kotlinc", ("-version",)),
    "ruby": ("ruby", ("--version",)),
    "dart": ("dart", ("--version",)),
    "matlab": ("matlab", ("-help",)),
    "fortran": ("gfortran", ("--version",)),
    "delphi-pascal": ("fpc", ("-iV",)),
    "html": ("htmlhint", ("--version",)),
    "css": ("stylelint", ("--version",)),
    "shell": ("bash", ("--version",)),
    "perl": ("perl", ("--version",)),
    "lua": ("lua", ("-v",)),
    "haskell": ("ghc", ("--version",)),
}

def probe_toolchains(language_ids: list[str] | None = None) -> dict[str, Any]:
    """Run only fixed version probes with strict time/output limits."""
    known = {item["id"]: item for item in LANGUAGES}
    selected = [str(value).strip().lower() for value in (language_ids or list(known))]
    unknown = sorted(set(selected) - set(known))
    if unknown:
        raise ValueError("Unknown language IDs: " + ", ".join(unknown))

    results = []
    for language_id in selected:
        item = known[language_id]
        executable, args = PROBES[language_id]
        resolved = sys.executable if executable == "python" else shutil.which(executable)
        entry: dict[str, Any] = {
            "id": language_id, "name": item["name"], "executable": executable,
            "available": bool(resolved), "version": None, "status": "not_found",
            "detail": None,
        }
        if resolved:
            try:
                completed = subprocess.run(
                    [resolved, *args], capture_output=True, text=True,
                    timeout=3, check=False, shell=False,
                    stdin=subprocess.DEVNULL, env={"PATH": ""},
                )
                output = (completed.stdout or "") + "\n" + (completed.stderr or "")
                first_line = next((line.strip() for line in output.splitlines() if line.strip()), "")
                entry.update({
                    "status": "ok" if completed.returncode == 0 else "nonzero_exit",
                    "version": first_line[:240] or None,
                    "detail": None if completed.returncode == 0 else f"Exit code {completed.returncode}",
                })
            except subprocess.TimeoutExpired:
                entry.update({"status": "timeout", "detail": "Version probe exceeded 3 seconds."})
            except OSError as exc:
                entry.update({"status": "launch_error", "detail": str(exc)[:200]})
        results.append(entry)
    return {
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "check_type": "Fixed version probes only; no project code or install command executed",
        "languages": results,
    }
