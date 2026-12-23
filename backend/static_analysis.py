"""Non-executing built-in source analysis for registered JARMAR workspaces."""
from __future__ import annotations

import ast
import json
from pathlib import Path
from typing import Any

from backend.workspaces import IGNORED_NAMES, MAX_FILE_BYTES, WorkspaceError, _root
from backend.web_static_analysis import analyze_css, analyze_html
from backend.script_static_analysis import analyze_javascript

MAX_ANALYSIS_FILES = 500


def _python_diagnostics(source: str, relative: str) -> tuple[bool, list[dict[str, Any]]]:
    diagnostics: list[dict[str, Any]] = []
    try:
        tree = ast.parse(source, filename=relative)
    except SyntaxError as exc:
        return False, [{"path": relative, "line": exc.lineno or 1, "column": exc.offset or 1,
                        "severity": "error", "code": "PY-SYNTAX",
                        "message": (exc.msg or "Invalid Python syntax")[:300],
                        "fix_suggestion": "Review the indicated syntax location; no automatic edit is proposed."}]
    for node in ast.walk(tree):
        if isinstance(node, ast.ExceptHandler) and node.type is None:
            diagnostics.append({"path": relative, "line": node.lineno, "column": node.col_offset + 1,
                                "severity": "warning", "code": "PY-BARE-EXCEPT",
                                "message": "Bare except catches every exception; catch a specific exception when possible.",
                                "fix_suggestion": "Consider catching Exception or a narrower exception type.",
                                "preview": {"before": "except:", "after": "except Exception:"}})
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in {"eval", "exec"}:
            diagnostics.append({"path": relative, "line": node.lineno, "column": node.col_offset + 1,
                                "severity": "warning", "code": "PY-DYNAMIC-CODE",
                                "message": f"Use of {node.func.id}() dynamically evaluates code; review the input and consider a safer alternative.",
                                "fix_suggestion": "Avoid evaluating input as code. Use a parser, explicit dispatch table, or suitable data format."})
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for default in node.args.defaults:
                if isinstance(default, (ast.List, ast.Dict, ast.Set)):
                    diagnostics.append({"path": relative, "line": default.lineno, "column": default.col_offset + 1,
                                        "severity": "warning", "code": "PY-MUTABLE-DEFAULT",
                                        "message": f"Function '{node.name}' uses a mutable default argument.",
                                        "fix_suggestion": "Use None as the default and create a fresh collection inside the function when needed."})
    return True, diagnostics


def analyze_project(workspace_id: str) -> dict[str, Any]:
    """Parse supported source formats and report conservative static diagnostics."""
    _, root = _root(workspace_id)
    diagnostics: list[dict[str, Any]] = []
    checked: list[str] = []
    unsupported = 0
    visited = 0
    for file in root.rglob("*"):
        relative = file.relative_to(root)
        if any(part.startswith(".") or part in IGNORED_NAMES for part in relative.parts):
            continue
        try:
            if file.is_symlink() or not file.is_file():
                continue
            file.resolve(strict=True).relative_to(root)
            if file.stat().st_size > MAX_FILE_BYTES:
                continue
        except (OSError, RuntimeError, ValueError):
            continue
        suffix = file.suffix.lower()
        if suffix not in {".py", ".json", ".html", ".htm", ".css", ".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx", ".mts", ".cts"}:
            continue
        if visited >= MAX_ANALYSIS_FILES:
            break
        visited += 1
        try:
            source = file.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            diagnostics.append({"path": relative.as_posix(), "line": 1, "column": 1,
                                "severity": "error", "code": "FILE-READ",
                                "message": "File could not be read as UTF-8 text.",
                                "fix_suggestion": "Save the file as UTF-8 text before analysis."})
            continue
        name = relative.as_posix()
        if suffix == ".py":
            valid, found = _python_diagnostics(source, name)
            diagnostics.extend(found)
            if valid:
                checked.append(name)
        elif suffix == ".json":
            try:
                json.loads(source)
                checked.append(name)
            except json.JSONDecodeError as exc:
                diagnostics.append({"path": name, "line": exc.lineno, "column": exc.colno,
                                    "severity": "error", "code": "JSON-SYNTAX",
                                    "message": exc.msg[:300],
                                    "fix_suggestion": "Correct the JSON syntax at the reported line and column; no automatic edit is proposed."})
        elif suffix in {".html", ".htm"}:
            diagnostics.extend(analyze_html(source, name))
            checked.append(name)
        elif suffix == ".css":
            diagnostics.extend(analyze_css(source, name))
            checked.append(name)
        elif suffix in {".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx", ".mts", ".cts"}:
            diagnostics.extend(analyze_javascript(source, name))
            checked.append(name)
    errors = sum(item["severity"] == "error" for item in diagnostics)
    warnings = sum(item["severity"] == "warning" for item in diagnostics)
    return {
        "status": "failed" if errors else ("warnings" if warnings else "passed"),
        "files_checked": len(checked) + errors,
        "checked": checked[:200],
        "diagnostics": diagnostics[:500],
        "fix_preview_count": sum("preview" in item for item in diagnostics),
        "automatic_fixes_applied": 0,
        "diagnostics_truncated": len(diagnostics) > 500,
        "warnings": warnings,
        "errors": errors,
        "unsupported_languages": ["C", "C++", "C#", "Java", "R", "SQL", "Rust", "PHP", "Visual Basic", "Go", "Swift", "Kotlin", "Ruby", "Dart", "MATLAB", "Fortran", "Delphi/Object Pascal", "Shell", "Perl", "Lua", "Haskell"],
        "execution_performed": False,
    }
