import asyncio
import base64

import pytest

from backend import github


class FakeResponse:
    def __init__(self, payload, status_code=200):
        self.payload = payload
        self.status_code = status_code
        self.is_success = 200 <= status_code < 300

    def json(self):
        return self.payload

    def raise_for_status(self):
        if not self.is_success:
            raise github.httpx.HTTPStatusError(
                "request failed",
                request=github.httpx.Request("GET", "https://api.github.com/test"),
                response=github.httpx.Response(self.status_code),
            )


class FakeClient:
    def __init__(self, *args, **kwargs):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return None

    async def get(self, url, **kwargs):
        if url.endswith("/branches"):
            return FakeResponse([
                {"name": "main", "commit": {"sha": "main-sha"}, "protected": True},
                {"name": "feature/demo", "commit": {"sha": "feature-sha"}, "protected": False},
            ])
        if url.endswith("/git/trees/main-sha") or url.endswith("/git/trees/feature-sha"):
            return FakeResponse({"tree": [
                {"path": "README.md"},
                {"path": "backend/main.py"},
                {"path": "tests/test_main.py"},
            ]})
        if url.endswith("/contents/README.md"):
            encoded = base64.b64encode(b"# Branch README").decode()
            return FakeResponse({"encoding": "base64", "content": encoded})
        if url.endswith("/Obito-33/Jarmar"):
            return FakeResponse({
                "full_name": "Obito-33/Jarmar",
                "description": "JARMAR",
                "default_branch": "main",
                "language": "Python",
                "stargazers_count": 3,
                "html_url": "https://github.com/Obito-33/Jarmar",
            })
        raise AssertionError(f"Unexpected GitHub URL: {url}")


def test_list_public_branches_includes_default_and_protection(monkeypatch):
    monkeypatch.setattr(github.httpx, "AsyncClient", FakeClient)
    result = asyncio.run(github.list_public_branches("Obito-33/Jarmar"))

    assert result["default_branch"] == "main"
    assert [branch["name"] for branch in result["branches"]] == ["main", "feature/demo"]
    assert result["branches"][0]["protected"] is True
    assert result["read_only"] is True


def test_inspect_public_repository_uses_selected_branch(monkeypatch):
    monkeypatch.setattr(github.httpx, "AsyncClient", FakeClient)
    result = asyncio.run(
        github.inspect_public_repository("https://github.com/Obito-33/Jarmar", "feature/demo")
    )

    assert result["default_branch"] == "main"
    assert result["selected_branch"] == "feature/demo"
    assert result["file_count"] == 3
    assert result["readme_excerpt"] == "# Branch README"
    assert result["read_only"] is True


def test_invalid_repository_is_rejected_before_network_call():
    with pytest.raises(github.GitHubInspectionError):
        asyncio.run(github.list_public_branches("not a repository"))
