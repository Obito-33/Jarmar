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

LEARNING_PATHS: dict[str, dict[str, list[str]]] = {
    "python": {"beginner":["Syntax, variables, built-in types, conditions, loops, functions","Lists, dictionaries, sets, files and exceptions"],"intermediate":["Modules, packages, virtual environments, classes and typing","HTTP APIs, databases, pytest and debugging"],"advanced":["Asyncio, concurrency, profiling, packaging and application architecture"],"expert":["Python data model, interpreter behavior, performance trade-offs and production system design"]},
    "c": {"beginner":["Compilation model, types, operators, control flow and functions","Arrays, strings, structs and header files"],"intermediate":["Pointers, memory allocation, file I/O, preprocessing and modular builds"],"advanced":["Undefined behavior, memory layout, concurrency, profiling and secure C"],"expert":["ABI, compiler optimization, systems interfaces and portable library design"]},
    "java": {"beginner":["Syntax, primitive/reference types, control flow and methods","Classes, interfaces, arrays and exceptions"],"intermediate":["Collections, generics, streams, Maven/Gradle and unit tests"],"advanced":["JVM memory, concurrency, networking, profiling and application architecture"],"expert":["JVM internals, garbage collection, performance engineering and distributed systems"]},
    "cpp": {"beginner":["Syntax, types, control flow, functions and classes","References, pointers, arrays and standard library basics"],"intermediate":["RAII, templates, STL, smart pointers and CMake"],"advanced":["Move semantics, concurrency, metaprogramming, profiling and safe API design"],"expert":["Object model, ABI, compiler optimization and large-scale systems architecture"]},
    "csharp": {"beginner":["Syntax, types, control flow, methods and classes","Interfaces, collections and exceptions"],"intermediate":["LINQ, generics, async/await, NuGet and unit testing"],"advanced":["CLR, dependency injection, performance, networking and .NET architecture"],"expert":["Runtime internals, profiling, distributed services and production design"]},
    "javascript": {"beginner":["Values, variables, functions, arrays, objects and control flow","DOM basics, modules and browser events"],"intermediate":["Promises, async/await, fetch, Node.js and package management"],"advanced":["Event loop, closures, performance, security and frontend/backend architecture"],"expert":["Runtime internals, rendering performance and scalable JavaScript systems"]},
    "r": {"beginner":["R syntax, vectors, factors, lists, data frames and functions","Importing data and basic visualization"],"intermediate":["Data transformation, packages, statistical tests and reproducible reports"],"advanced":["Modeling, vectorization, profiling and package development"],"expert":["Statistical computing, numerical methods and reproducible analytical systems"]},
    "sql": {"beginner":["Tables, data types, SELECT, filtering, sorting and aggregates","INSERT, UPDATE, DELETE and constraints"],"intermediate":["Joins, subqueries, CTEs, views and normalization"],"advanced":["Indexes, transactions, isolation, query plans and window functions"],"expert":["Query optimization, database internals, data modeling and distributed SQL trade-offs"]},
    "rust": {"beginner":["Syntax, variables, functions, structs, enums and pattern matching","Cargo, modules and Result/Option"],"intermediate":["Ownership, borrowing, lifetimes, traits and collections"],"advanced":["Concurrency, async Rust, unsafe boundaries, macros and profiling"],"expert":["Compiler model, API soundness, systems design and performance engineering"]},
    "php": {"beginner":["Syntax, variables, arrays, functions and control flow","Forms, HTTP basics and database access"],"intermediate":["Composer, namespaces, OOP, exceptions and testing"],"advanced":["Security, modern PHP types, performance and framework architecture"],"expert":["Runtime behavior, scalable web architecture and production operations"]},
    "visual-basic": {"beginner":["VB syntax, variables, conditions, loops and procedures","Forms, events and basic classes"],"intermediate":["Collections, LINQ, .NET libraries and exception handling"],"advanced":["Async programming, application architecture, testing and interop"],"expert":["CLR behavior, maintainability and enterprise .NET design"]},
    "go": {"beginner":["Syntax, types, functions, structs and interfaces","Packages, modules and error handling"],"intermediate":["Goroutines, channels, HTTP services and testing"],"advanced":["Concurrency patterns, profiling, generics and service architecture"],"expert":["Runtime internals, distributed systems and production reliability"]},
    "typescript": {"beginner":["JavaScript foundations, types, interfaces and functions","Objects, arrays, modules and compiler configuration"],"intermediate":["Generics, unions, narrowing, async code and declarations"],"advanced":["Type-level programming, project references, build systems and API design"],"expert":["Type system limits, library design and large-scale application architecture"]},
    "swift": {"beginner":["Syntax, optionals, functions, structs and enums","Collections, protocols and error handling"],"intermediate":["ARC, generics, closures, concurrency and Swift Package Manager"],"advanced":["Actors, async/await, performance and app architecture"],"expert":["Swift runtime, memory model and production Apple-platform design"]},
    "kotlin": {"beginner":["Syntax, null safety, functions, classes and collections","Data classes, sealed types and extension functions"],"intermediate":["Coroutines, flows, generics, Gradle and Android fundamentals"],"advanced":["Structured concurrency, performance and multiplatform architecture"],"expert":["Kotlin compiler/runtime behavior and scalable mobile/server design"]},
    "ruby": {"beginner":["Syntax, objects, collections, blocks and methods","Files, exceptions and gems"],"intermediate":["Modules, metaprogramming basics, Bundler and testing"],"advanced":["Concurrency, performance, security and web application architecture"],"expert":["Ruby runtime, framework internals and production system design"]},
    "dart": {"beginner":["Syntax, types, functions, collections and null safety","Classes, futures and streams"],"intermediate":["Async/await, isolates, packages and Flutter widgets"],"advanced":["State management, rendering, testing and app architecture"],"expert":["Dart runtime, performance profiling and large Flutter application design"]},
    "matlab": {"beginner":["Workspace, arrays, scripts, functions and plotting","Tables, matrices and file import"],"intermediate":["Vectorization, numerical methods, toolboxes and testing"],"advanced":["Performance profiling, simulation and code generation"],"expert":["Numerical algorithm design, parallel computing and scientific workflow engineering"]},
    "fortran": {"beginner":["Program structure, types, control flow and procedures","Arrays, input/output and modules"],"intermediate":["Derived types, allocatable arrays, interfaces and build tools"],"advanced":["Numerical performance, parallelism, coarrays and interoperability"],"expert":["Compiler optimization, HPC architecture and scientific library design"]},
    "delphi-pascal": {"beginner":["Pascal syntax, types, control flow and procedures","Records, arrays, units and basic classes"],"intermediate":["Object-oriented design, generics, exceptions and project tooling"],"advanced":["Memory management, component frameworks, database access and testing"],"expert":["RTL/VCL/FMX internals, interoperability and maintainable desktop architecture"]},
    "html": {"beginner":["Document structure, elements, attributes, links and images","Forms, tables and semantic elements"],"intermediate":["Accessibility, metadata, responsive structure and browser APIs"],"advanced":["Web standards, performance, security boundaries and progressive enhancement"],"expert":["Semantic architecture, accessibility engineering and standards-based design"]},
    "css": {"beginner":["Selectors, cascade, specificity, box model and units","Typography, colors and spacing"],"intermediate":["Flexbox, Grid, responsive design and custom properties"],"advanced":["Container queries, animations, architecture and rendering performance"],"expert":["Design systems, maintainable CSS architecture and cross-browser debugging"]},
    "shell": {"beginner":["Commands, paths, variables, quoting and exit codes","Pipes, redirection, conditions and loops"],"intermediate":["Functions, arguments, traps, text processing and portable scripts"],"advanced":["Process control, defensive scripting, permissions and automation design"],"expert":["Shell portability, operational safety and reliable system orchestration"]},
    "perl": {"beginner":["Syntax, scalars, arrays, hashes and control flow","Regular expressions and file handling"],"intermediate":["References, modules, CPAN, packages and testing"],"advanced":["Object systems, performance, secure text processing and interoperability"],"expert":["Perl runtime behavior and robust automation/data-processing architecture"]},
    "lua": {"beginner":["Syntax, values, tables, functions and control flow","Modules and basic scripting"],"intermediate":["Metatables, coroutines, iterators and embedding"],"advanced":["Garbage collection, performance, sandboxing and host integration"],"expert":["VM internals, embedding architecture and safe extension design"]},
    "haskell": {"beginner":["Expressions, functions, types, lists and pattern matching","Modules and recursion"],"intermediate":["Typeclasses, algebraic data types, higher-order functions and IO"],"advanced":["Monads, applicatives, laziness, concurrency and performance"],"expert":["Type system design, compiler concepts and functional architecture"]},
}


def _with_learning_path(item: dict[str, Any]) -> dict[str, Any]:
    result = dict(item)
    result["learning_path"] = LEARNING_PATHS.get(item["id"], {})
    return result


def list_languages() -> dict[str, Any]:
    return {
        "count": len(LANGUAGES),
        "coverage_goal": "beginner-to-advanced practical assistance",
        "proficiency_claim": "not_certified_or_guaranteed",
        "toolchain_status": "query_available_at_/api/languages/toolchains",
        "languages": [_with_learning_path(item) for item in LANGUAGES],
    }


def get_language(language_id: str) -> dict[str, Any] | None:
    item = _BY_ID.get(language_id.strip().lower())
    return _with_learning_path(item) if item else None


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
