from backend.languages import detect_languages, get_language, list_languages


def test_catalogue_contains_requested_language_families():
    catalogue = list_languages()
    assert catalogue["count"] == 26
    names = {item["name"] for item in catalogue["languages"]}
    assert {"Python", "C", "Java", "C++", "C#", "JavaScript", "R", "SQL",
            "Rust", "PHP", "Visual Basic", "Go", "TypeScript", "Swift",
            "Kotlin", "Ruby", "Dart", "MATLAB", "Fortran",
            "Delphi / Object Pascal", "HTML", "CSS", "Shell / Bash",
            "Perl", "Lua", "Haskell"} <= names
    assert catalogue["toolchain_status"] == "not_checked"


def test_detect_languages_from_project_extensions():
    result = detect_languages(["src/main.py", "web/App.tsx", "db/schema.sql", "README.md"])
    assert {item["id"] for item in result["detected"]} == {"python", "typescript", "sql"}
    assert result["unknown_extensions"] == [".md"]


def test_matlab_and_object_pascal_extension_ambiguity_is_preserved():
    result = detect_languages(["analysis/model.m", "src/unit.pas"])
    assert {item["id"] for item in result["detected"]} == {"matlab", "delphi-pascal"}
    assert get_language("rust")["name"] == "Rust"
    assert get_language("not-a-language") is None
