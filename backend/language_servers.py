"""Optional Language Server Protocol (LSP) executable discovery.

This module only checks whether known server executables are on PATH. It does
not launch servers, install packages, or open project files.
"""
from __future__ import annotations

import shutil
from datetime import datetime, timezone
from typing import Any

# Names are executable entry points commonly used by the ecosystem. Several
# languages intentionally have multiple alternatives; availability is not
# proof that a server is configured or compatible with a particular project.
LANGUAGE_SERVERS: dict[str, dict[str, Any]] = {
    "python": {"servers": ["pyright-langserver", "pylsp"], "note": "Pyright or python-lsp-server"},
    "c": {"servers": ["clangd"], "note": "clangd"},
    "cpp": {"servers": ["clangd"], "note": "clangd"},
    "java": {"servers": ["jdtls"], "note": "Eclipse JDT Language Server"},
    "csharp": {"servers": ["OmniSharp"], "note": "OmniSharp; .NET SDK may also be required"},
    "javascript": {"servers": ["typescript-language-server"], "note": "TypeScript language server"},
    "r": {"servers": ["R"], "note": "R installation with languageserver package; package is not verified"},
    "sql": {"servers": ["sqls", "sql-language-server"], "note": "SQL language server"},
    "rust": {"servers": ["rust-analyzer"], "note": "rust-analyzer"},
    "php": {"servers": ["intelephense"], "note": "Intelephense"},
    "visual-basic": {"servers": ["OmniSharp"], "note": "OmniSharp / .NET tooling"},
    "go": {"servers": ["gopls"], "note": "gopls"},
    "typescript": {"servers": ["typescript-language-server"], "note": "TypeScript language server"},
    "swift": {"servers": ["sourcekit-lsp"], "note": "SourceKit-LSP"},
    "kotlin": {"servers": ["kotlin-language-server"], "note": "Kotlin Language Server"},
    "ruby": {"servers": ["ruby-lsp"], "note": "Ruby LSP"},
    "dart": {"servers": ["dart"], "note": "Dart analysis server is bundled with Dart SDK"},
    "matlab": {"servers": ["matlab"], "note": "MATLAB editor services; availability is not deeply probed"},
    "fortran": {"servers": ["fortls"], "note": "fortls"},
    "delphi-pascal": {"servers": ["pasls"], "note": "Pascal language server"},
    "html": {"servers": ["vscode-html-language-server"], "note": "VS Code HTML language server"},
    "css": {"servers": ["vscode-css-language-server"], "note": "VS Code CSS language server"},
    "shell": {"servers": ["bash-language-server"], "note": "bash-language-server"},
    "perl": {"servers": ["Perl::LanguageServer"], "note": "Perl::LanguageServer"},
    "lua": {"servers": ["lua-language-server"], "note": "LuaLS"},
    "haskell": {"servers": ["haskell-language-server-wrapper"], "note": "Haskell Language Server"},
}


def discover_language_servers(language_ids: list[str] | None = None) -> dict[str, Any]:
    """Return PATH-only availability for known LSP server entry points."""
    selected = language_ids or list(LANGUAGE_SERVERS)
    normalized = [str(value).strip().lower() for value in selected]
    unknown = sorted(set(normalized) - set(LANGUAGE_SERVERS))
    if unknown:
        raise ValueError("Unknown language IDs: " + ", ".join(unknown))

    results = []
    for language_id in normalized:
        profile = LANGUAGE_SERVERS[language_id]
        found = [name for name in profile["servers"] if shutil.which(name)]
        results.append({
            "id": language_id,
            "available_servers": found,
            "candidates": profile["servers"],
            "status": "available" if found else "not_found",
            "note": profile["note"],
        })
    return {
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "check_type": "PATH lookup only; no language server was launched",
        "languages": results,
    }
