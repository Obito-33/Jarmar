"""JARMAR programming-language catalogue and project detection helpers.

This registry describes language metadata and safe capability expectations. It does
not claim that compilers, SDKs, or framework runtimes are installed locally.
"""
from __future__ import annotations

from pathlib import PurePosixPath
from typing import Any

LANGUAGES: list[dict[str, Any]] = [
    {"id":"python","name":"Python","category":"general-purpose","extensions":[".py",".pyw"],"toolchains":["python","pip","pytest","ruff"],"paradigms":["procedural","object-oriented","functional"]},
    {"id":"c","name":"C","category":"systems","extensions":[".c",".h"],"toolchains":["gcc","clang","cl"],"paradigms":["procedural","systems"]},
    {"id":"java","name":"Java","category":"general-purpose","extensions":[".java"],"toolchains":["java","javac","maven","gradle"],"paradigms":["object-oriented","concurrent"]},
    {"id":"cpp","name":"C++","category":"systems","extensions":[".cc",".cpp",".cxx",".hpp",".hh",".hxx"],"toolchains":["g++","clang++","cmake","ninja"],"paradigms":["procedural","object-oriented","generic","systems"]},
    {"id":"csharp","name":"C#","category":"general-purpose","extensions":[".cs"],"toolchains":["dotnet"],"paradigms":["object-oriented","functional","component-oriented"]},
    {"id":"javascript","name":"JavaScript","category":"web","extensions":[".js",".mjs",".cjs"],"toolchains":["node","npm","pnpm","yarn"],"paradigms":["event-driven","functional","object-oriented"]},
    {"id":"r","name":"R","category":"data-science","extensions":[".r",".R"],"toolchains":["R","Rscript"],"paradigms":["functional","statistical"]},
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
    {"id":"html","name":"HTML","category":"web","extensions":[".html",".htm"],"toolchains":["browser","html-validators"],"paradigms":["markup"]},
    {"id":"css","name":"CSS","category":"web","extensions":[".css"],"toolchains":["browser","stylelint"],"paradigms":["stylesheet"]},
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


def list_languages() -> dict[str, Any]:
    """Return a stable public catalogue without implying local toolchain availability."""
    return {
        "count": len(LANGUAGES),
        "coverage_goal": "beginner-to-advanced practical assistance",
        "proficiency_claim": "not_certified_or_guaranteed",
        "toolchain_status": "not_checked",
        "languages": LANGUAGES,
    }


def get_language(language_id: str) -> dict[str, Any] | None:
    item = _BY_ID.get(language_id.strip().lower())
    return dict(item) if item else None


def detect_languages(paths: list[str]) -> dict[str, Any]:
    """Infer languages from file extensions; ambiguous extensions remain multi-match."""
    matches: dict[str, set[str]] = {}
    unknown: list[str] = []
    for raw_path in paths[:2000]:
        extension = PurePosixPath(str(raw_path)).suffix.lower()
        ids = _EXTENSION_INDEX.get(extension, [])
        if not ids:
            if extension:
                unknown.append(extension)
            continue
        for language_id in ids:
            matches.setdefault(language_id, set()).add(str(raw_path))
    detected = []
    for language_id, files in sorted(matches.items()):
        item = _BY_ID[language_id]
        detected.append({
            "id": language_id,
            "name": item["name"],
            "files": sorted(files)[:100],
            "file_count": len(files),
        })
    return {
        "detected": detected,
        "unknown_extensions": sorted(set(unknown)),
        "files_considered": min(len(paths), 2000),
        "note": "Extension-based hints only; inspect project manifests and file contents before choosing a build or test tool.",
    }
