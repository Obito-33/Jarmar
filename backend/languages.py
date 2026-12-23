"""JARMAR programming language catalogue, project hints and toolchain checks.

Toolchain checks only resolve fixed executable names on PATH; they never execute them.
"""
from __future__ import annotations

import shutil
import sys
from datetime import datetime, timezone
from pathlib import PurePosixPath
from typing import Any

LANGUAGES: list[dict[str, Any]] = [
    {"id":"python","name":"Python","category":"general-purpose","extensions":[".py",".pyw"],"toolchains":["python","pip","pytest","ruff"],"paradigms":["procedural","object-oriented","functional"]},
    {"id":"c","name":"C","category":"systems","extensions":[".c",".h"],"toolchains":["gcc","clang","cl"],"paradigms":["procedural","systems"]},
    {"id":"java","name":"Java","category":"general-purpose","extensions":[".java"],"toolchains":["java","javac","maven","gradle"],"paradigms":["object-oriented","concurrent"]},
    {"id":"cpp","name":"C++","category":"systems","extensions":[".cc",".cpp",".cxx",".hpp",".hh",".hxx"],"toolchains":["g++","clang++","cmake","ninja"],"paradigms":["procedural","object-oriented","generic","systems"]},
    {"id":"csharp","name":"C#","category":"general-purpose","extensions":[".cs"],"toolchains":["dotnet"],"paradigms":["object-oriented","functional","component-oriented"]},
    {"id":"javascript","name":"JavaScript","category":"web","extensions":[".js",".mjs",".cjs"],"toolchains":["node","npm","pnpm","yarn"],"paradigms":["event-driven","functional","object-oriented"]},
    {"id":"r","name":"R","category":"data-science","extensions":[".r"],"toolchains":["R","Rscript"],"paradigms":["functional","statistical"]},
    {"id":"sql","name":"SQL","category":"database","extensions":[".sql"],"toolchains":["sqlite3","psql","mysql","sqlcmd"],"paradigms":["declarative"]},
    {"id":"rust","name":"Rust","category":"systems","extensions":[".rs"],"toolchains":["rustc","cargo","rustfmt","clippy"],"paradigms":["systems","functional","concurrent"]},
    {"id":"php","name":"PHP","category":"web","extensions":[".php"],"toolchains":["php","composer"],"paradigms":["procedural","object-oriented"]},
    {"id":"visual-basic","name":"Visual Basic","category":"general-purpose","extensions":[".vb"],"toolchains":["dotnet","vbc"],"paradigms":["object-oriented","event-driven"]},
    {"id":"go","name":"Go","category":"systems","extensions":[".go"],"toolchains":["go","gofmt","golangci-lint"],"paradigms":["procedural","concurrent"]},
    {"id":"typescript","name":"TypeScript","category":"web","extensions":[".ts",".tsx"],"toolchains":["tsc","node","npm"],"paradigms":["object-oriented","functional","typed"]},
    {"id":"swift","name":"Swift","category":"mobile","extensions":[".swift"],"toolchains":["swift","swiftc","xcodebuild"],"paradigms":["protocol-oriented","object-oriented","functional"]},
    {"id":"kotlin","name":"Kotlin","category":"mobile","extensions":[".kt",".kts"],"toolchains":["kotlinc","gradle"],"paradigms":["object-oriented","functional","concurrent"]},
    {"id":"ruby","name":"Ruby","category":"web","extensions":[".rb"],"toolchains":["ruby","gem","bundle"],"paradigms":["object-oriented","functional"]},
    {"id":"dart","name":"Dart","category":"mobile","extensions":[".dart"],"toolchains":["dart","flutter","pub"],"paradigms":["object-oriented","reactive"]},
    {"id":"matlab","name":"MATLAB","category":"scientific","extensions":[".m"],"toolchains":["matlab"],"paradigms":["array-oriented","procedural"]},
    {"id":"fortran","name":"Fortran","category":"scientific","extensions":[".f",".for",".f90",".f95",".f03",".f08"],"toolchains":["gfortran","ifx","flang"],"paradigms":["procedural","array-oriented"]},
    {"id":"delphi-pascal","name":"Delphi / Object Pascal","category":"general-purpose","extensions":[".pas",".pp",".dpr"],"toolchains":["fpc","dcc32","dcc64"],"paradigms":["procedural","object-oriented"]},
    {"id":"html","name":"HTML","category":"web","extensions":[".html",".htm"],"toolchains":["htmlhint"],"paradigms":["markup"]},
    {"id":"css","name":"CSS","category":"web","extensions":[".css"],"toolchains":["stylelint"],"paradigms":["stylesheet"]},
    {"id":"shell","name":"Shell / Bash","category":"automation","extensions":[".sh",".bash"],"toolchains":["bash","sh","shellcheck"],"paradigms":["command","automation"]},
    {"id":"perl","name":"Perl","category":"general-purpose","extensions":[".pl",".pm"],"toolchains":["perl","cpanm"],"paradigms":["procedural","scripting","object-oriented"]},
    {"id":"lua","name":"Lua","category":"scripting","extensions":[".lua"],"toolchains":["lua","luajit","luarocks"],"paradigms":["procedural","scripting"]},
    {"id":"haskell","name":"Haskell","category":"functional","extensions":[".hs",".lhs"],"toolchains":["ghc","cabal","stack"],"paradigms":["functional","lazy","typed"]},
]

_BY_ID = {item["id"]: item for item in LANGUAGES}
_EXTENSION_INDEX: dict[str, list[str]] = {}
for _item in LANGUAGES:
    for _extension in _item["extensions"]:
        _EXTENSION_INDEX.setdefault(_extension.lower(), []).append(_item["id"])

_MANIFEST_HINTS: dict[str, tuple[str, ...]] = {
    "pyproject.toml": ("python",), "requirements.txt": ("python",),
    "pipfile": ("python",), "poetry.lock": ("python",),
    "cargo.toml": ("rust",), "go.mod": ("go",), "go.sum": ("go",),
    "package.json": ("javascript",), "tsconfig.json": ("typescript",),
    "composer.json": ("php",), "pom.xml": ("java",),
    "build.gradle": ("java", "kotlin"), "build.gradle.kts": ("kotlin",),
    "settings.gradle": ("java", "kotlin"), "settings.gradle.kts": ("kotlin",),
    "pubspec.yaml": ("dart",), "package.swift": ("swift",),
    "gemfile": ("ruby",), "description": ("r",),
    "stack.yaml": ("haskell",), "cabal.project": ("haskell",),
    "cmakelists.txt": ("c", "cpp"), "composer.lock": ("php",),
    "global.json": ("csharp", "visual-basic"),
}
_MANIFEST_SUFFIX_HINTS: dict[str, tuple[str, ...]] = {
    ".csproj": ("csharp",), ".vbproj": ("visual-basic",),
    ".dproj": ("delphi-pascal",), ".vcxproj": ("c", "cpp"),
    ".rproj": ("r",), ".sln": ("csharp", "visual-basic"),
}

def list_languages() -> dict[str, Any]:
    return {
        "count": len(LANGUAGES),
        "coverage_goal": "beginner-to-advanced practical assistance",
        "proficiency_claim": "not_certified_or_guaranteed",
        "toolchain_status": "query_available_at_/api/languages/toolchains",
        "languages": LANGUAGES,
    }


def get_language(language_id: str) -> dict[str, Any] | None:
    item = _BY_ID.get(language_id.strip().lower())
    return dict(item) if item else None


def detect_languages(paths: list[str]) -> dict[str, Any]:
    """Infer likely languages from source extensions and well-known manifests."""
    evidence: dict[str, dict[str, set[str]]] = {}
    unknown: list[str] = []
    considered = paths[:5000]
    for raw_path in considered:
        path = PurePosixPath(str(raw_path).replace("\\", "/"))
        name = path.name.casefold()
        extension = path.suffix.lower()
        for language_id in _EXTENSION_INDEX.get(extension, []):
            evidence.setdefault(language_id, {"extensions": set(), "manifests": set()})["extensions"].add(str(raw_path))
        manifest_ids = set(_MANIFEST_HINTS.get(name, ())) | set(_MANIFEST_SUFFIX_HINTS.get(extension, ()))
        for language_id in manifest_ids:
            evidence.setdefault(language_id, {"extensions": set(), "manifests": set()})["manifests"].add(str(raw_path))
        if extension and extension not in _EXTENSION_INDEX and name not in _MANIFEST_HINTS and extension not in _MANIFEST_SUFFIX_HINTS:
            unknown.append(extension)
    detected = []
    for language_id, sources in sorted(evidence.items()):
        item = _BY_ID[language_id]
        files = sorted(sources["extensions"] | sources["manifests"])
        detected.append({
            "id": language_id, "name": item["name"], "files": files[:100],
            "file_count": len(files),
            "evidence": {"source_files": len(sources["extensions"]), "manifests": len(sources["manifests"])},
        })
    return {
        "detected": detected, "unknown_extensions": sorted(set(unknown)),
        "files_considered": len(considered), "truncated": len(paths) > len(considered),
        "note": "Manifest and extension hints only; inspect source and project configuration before selecting build or test commands.",
    }


def check_toolchains(language_ids: list[str] | None = None) -> dict[str, Any]:
    """Check fixed executable names on PATH without executing any program."""
    selected = language_ids or list(_BY_ID)
    normalized = [str(value).strip().lower() for value in selected]
    unknown = sorted(set(normalized) - set(_BY_ID))
    if unknown:
        raise ValueError("Unknown language IDs: " + ", ".join(unknown))
    results = []
    for language_id in normalized:
        item = _BY_ID[language_id]
        available, missing = [], []
        for command in item["toolchains"]:
            found = sys.executable if command == "python" else shutil.which(command)
            (available if found else missing).append(command)
        results.append({
            "id": language_id, "name": item["name"], "available": available,
            "missing": missing, "ready": bool(available),
            "status": "available" if available else "not_found",
        })
    return {
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "check_type": "PATH lookup only; no compiler or tool was executed",
        "languages": results,
    }
