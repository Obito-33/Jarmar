from backend.languages import check_toolchains, detect_languages, get_language, list_languages


def test_catalogue_contains_requested_language_families():
    catalogue = list_languages()
    assert catalogue["count"] == 26
    assert all(set(item["learning_path"]) == {"beginner", "intermediate", "advanced", "expert"} for item in catalogue["languages"])
    names = {item["name"] for item in catalogue["languages"]}
    assert {"Python", "C", "Java", "C++", "C#", "JavaScript", "R", "SQL",
            "Rust", "PHP", "Visual Basic", "Go", "TypeScript", "Swift",
            "Kotlin", "Ruby", "Dart", "MATLAB", "Fortran",
            "Delphi / Object Pascal", "HTML", "CSS", "Shell / Bash",
            "Perl", "Lua", "Haskell"} <= names


def test_detect_languages_from_extensions_and_manifests():
    result = detect_languages([
        "src/main.py", "web/App.tsx", "db/schema.sql", "README.md",
        "Cargo.toml", "package.json", "tsconfig.json", "pubspec.yaml", "app.csproj", "desktop.dproj"
    ])
    ids = {item["id"] for item in result["detected"]}
    assert {"python", "typescript", "sql", "rust", "javascript", "dart", "csharp", "delphi-pascal"} <= ids
    assert result["unknown_extensions"] == [".md"]


def test_matlab_extension_ambiguity_is_preserved():
    result = detect_languages(["analysis/model.m", "src/unit.pas"])
    assert {item["id"] for item in result["detected"]} == {"matlab", "delphi-pascal"}
    assert get_language("rust")["name"] == "Rust"
    assert "ownership" in " ".join(get_language("rust")["learning_path"]["intermediate"]).lower()
    assert get_language("not-a-language") is None


def test_toolchain_check_is_lookup_only_and_rejects_unknown_ids():
    result = check_toolchains(["python", "rust"])
    assert result["check_type"].startswith("PATH lookup only")
    assert len(result["languages"]) == 2
    assert result["languages"][0]["id"] == "python"
    try:
        check_toolchains(["not-a-language"])
    except ValueError as exc:
        assert "Unknown language IDs" in str(exc)
    else:
        raise AssertionError("unknown language ID should be rejected")


def test_analyzer_registry_covers_all_languages_and_is_lookup_only(monkeypatch):
    from backend.analyzers import ANALYZERS, discover_analyzers
    monkeypatch.setattr("backend.analyzers.shutil.which", lambda name: "/tools/" + name if name == "ruff" else None)
    result = discover_analyzers()
    assert len(ANALYZERS) == 26
    assert result["language_count"] == 26
    python = next(item for item in result["languages"] if item["id"] == "python")
    assert python["available"] == ["ruff"]
    assert result["check_type"].startswith("PATH lookup only")
    try:
        discover_analyzers(["not-a-language"])
    except ValueError as exc:
        assert "Unknown language IDs" in str(exc)
    else:
        raise AssertionError("unknown language ID should be rejected")
