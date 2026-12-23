"""Safe discovery of language-specific static analysis tools.
Only fixed executable names are resolved on PATH. No analyzer is launched.
"""
from __future__ import annotations
import shutil
from datetime import datetime, timezone
from typing import Any

ANALYZERS: dict[str, tuple[str, ...]] = {
    "python": ("ruff", "mypy", "pyright"), "c": ("clang-tidy", "cppcheck"),
    "java": ("checkstyle", "spotbugs"), "cpp": ("clang-tidy", "cppcheck"),
    "csharp": ("dotnet-format", "roslynator"), "javascript": ("eslint",),
    "r": ("Rscript", "lintr"), "sql": ("sqlfluff",), "rust": ("cargo", "clippy-driver"),
    "php": ("phpstan", "psalm"), "visual-basic": ("dotnet-format",),
    "go": ("golangci-lint", "staticcheck", "go"), "typescript": ("tsc", "eslint"),
    "swift": ("swiftlint",), "kotlin": ("detekt", "ktlint"), "ruby": ("rubocop",),
    "dart": ("dart",), "matlab": (), "fortran": ("fortitude", "flint"),
    "delphi-pascal": ("fpc",), "html": ("htmlhint",), "css": ("stylelint",),
    "shell": ("shellcheck",), "perl": ("perlcritic",), "lua": ("luacheck",),
    "haskell": ("hlint",),
}

def discover_analyzers(language_ids: list[str] | None = None) -> dict[str, Any]:
    """Return installed analyzer candidates using fixed PATH lookups only."""
    selected = [str(value).strip().lower() for value in (language_ids or list(ANALYZERS))]
    unknown = sorted(set(selected) - set(ANALYZERS))
    if unknown:
        raise ValueError("Unknown language IDs: " + ", ".join(unknown))
    results = []
    for language_id in selected:
        candidates = ANALYZERS[language_id]
        available = [name for name in candidates if shutil.which(name)]
        missing = [name for name in candidates if name not in available]
        results.append({"id": language_id, "candidates": list(candidates),
                        "available": available, "missing": missing,
                        "status": "available" if available else ("no_candidate" if not candidates else "not_found")})
    return {"checked_at": datetime.now(timezone.utc).isoformat(),
            "check_type": "PATH lookup only; no analyzer was executed or installed",
            "language_count": len(results), "languages": results}
