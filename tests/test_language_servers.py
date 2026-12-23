from backend.language_servers import discover_language_servers


def test_lsp_discovery_covers_all_requested_languages():
    result = discover_language_servers()
    assert len(result["languages"]) == 26
    assert result["check_type"].startswith("PATH lookup only")
    ids = {item["id"] for item in result["languages"]}
    assert {"python", "cpp", "typescript", "html", "css", "haskell"} <= ids


def test_lsp_discovery_can_check_selected_languages():
    result = discover_language_servers(["python", "rust"])
    assert [item["id"] for item in result["languages"]] == ["python", "rust"]


def test_lsp_discovery_rejects_unknown_language():
    try:
        discover_language_servers(["not-a-language"])
    except ValueError as exc:
        assert "Unknown language IDs" in str(exc)
    else:
        raise AssertionError("unknown language ID should be rejected")
