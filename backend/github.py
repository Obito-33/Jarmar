"""Read-only public GitHub repository and branch inspection."""
from __future__ import annotations

import base64
import re

import httpx

_REPO = re.compile(r"^[A-Za-z0-9_.-]{1,100}/[A-Za-z0-9_.-]{1,100}$")
_HEADERS = {
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
    "User-Agent": "JARMAR-local-agent",
}


class GitHubInspectionError(RuntimeError):
    """Raised when a public repository cannot be inspected safely."""


def _repository_name(repository: str) -> str:
    value = repository.strip().removeprefix("https://github.com/").strip("/")
    if not _REPO.fullmatch(value):
        raise GitHubInspectionError("Enter a public GitHub repository as owner/repository.")
    return value


async def list_public_branches(repository: str) -> dict[str, object]:
    """List up to 100 branches and their commit SHAs without changing the repository."""
    value = _repository_name(repository)
    try:
        async with httpx.AsyncClient(timeout=15.0, follow_redirects=False) as client:
            meta_response = await client.get(f"https://api.github.com/repos/{value}", headers=_HEADERS)
            if meta_response.status_code == 404:
                raise GitHubInspectionError("Repository not found or it is private.")
            if meta_response.status_code == 403:
                raise GitHubInspectionError("GitHub API rate limit reached. Try again later.")
            meta_response.raise_for_status()
            default_branch = meta_response.json().get("default_branch")
            response = await client.get(
                f"https://api.github.com/repos/{value}/branches",
                params={"per_page": 100},
                headers=_HEADERS,
            )
            if response.status_code == 404:
                raise GitHubInspectionError("Repository not found or it is private.")
            if response.status_code == 403:
                raise GitHubInspectionError("GitHub API rate limit reached. Try again later.")
            response.raise_for_status()
            payload = response.json()
        if not isinstance(payload, list):
            raise GitHubInspectionError("GitHub returned an invalid branch list.")
        branches = [
            {
                "name": item["name"],
                "commit_sha": item["commit"]["sha"],
                "protected": bool(item.get("protected", False)),
            }
            for item in payload
            if isinstance(item, dict)
            and isinstance(item.get("name"), str)
            and isinstance(item.get("commit"), dict)
            and isinstance(item["commit"].get("sha"), str)
        ]
        return {
            "repository": value,
            "default_branch": default_branch,
            "branches": branches,
            "read_only": True,
        }
    except GitHubInspectionError:
        raise
    except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
        raise GitHubInspectionError("Could not list branches through the GitHub API.") from exc


async def inspect_public_repository(repository: str, branch: str | None = None) -> dict[str, object]:
    value = _repository_name(repository)
    base = f"https://api.github.com/repos/{value}"
    try:
        async with httpx.AsyncClient(timeout=15.0, follow_redirects=False) as client:
            meta_response = await client.get(base, headers=_HEADERS)
            if meta_response.status_code == 404:
                raise GitHubInspectionError("Repository not found or it is private.")
            if meta_response.status_code == 403:
                raise GitHubInspectionError("GitHub API rate limit reached. Try again later.")
            meta_response.raise_for_status()
            meta = meta_response.json()
            default_branch = meta.get("default_branch")
            if not isinstance(default_branch, str) or not default_branch:
                raise GitHubInspectionError("Repository has no readable default branch.")

            selected_branch = branch.strip() if isinstance(branch, str) and branch.strip() else default_branch
            branch_response = await client.get(
                f"{base}/branches", params={"per_page": 100}, headers=_HEADERS
            )
            if branch_response.status_code == 403:
                raise GitHubInspectionError("GitHub API rate limit reached. Try again later.")
            branch_response.raise_for_status()
            branch_rows = branch_response.json()
            selected = next(
                (
                    item for item in branch_rows
                    if isinstance(item, dict) and item.get("name") == selected_branch
                    and isinstance(item.get("commit"), dict)
                    and isinstance(item["commit"].get("sha"), str)
                ),
                None,
            )
            if selected is None:
                raise GitHubInspectionError(
                    "That branch was not found in the first 100 public branches. Load the branch list and select an available branch."
                )
            tree_response = await client.get(
                f"{base}/git/trees/{selected['commit']['sha']}",
                params={"recursive": "1"},
                headers=_HEADERS,
            )
            tree_response.raise_for_status()
            tree = tree_response.json().get("tree", [])
            if not isinstance(tree, list):
                tree = []
            paths = [
                entry.get("path", "") for entry in tree
                if isinstance(entry, dict) and isinstance(entry.get("path"), str)
            ]
            top = sorted({path.split("/")[0] for path in paths if path})[:40]
            readme = ""
            readme_path = next((path for path in paths if path.lower() in {"readme.md", "readme"}), None)
            if readme_path:
                response = await client.get(
                    f"{base}/contents/{readme_path}",
                    params={"ref": selected_branch},
                    headers=_HEADERS,
                )
                if response.is_success:
                    payload = response.json()
                    if payload.get("encoding") == "base64" and isinstance(payload.get("content"), str):
                        readme = base64.b64decode(payload["content"]).decode(
                            "utf-8", errors="replace"
                        )[:5000]
    except GitHubInspectionError:
        raise
    except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
        raise GitHubInspectionError(
            "Could not inspect this repository through the GitHub API."
        ) from exc
    return {
        "full_name": meta.get("full_name", value),
        "description": meta.get("description"),
        "default_branch": default_branch,
        "selected_branch": selected_branch,
        "language": meta.get("language"),
        "stars": meta.get("stargazers_count", 0),
        "visibility": meta.get("visibility", "public"),
        "file_count": len(paths),
        "top_level": top,
        "readme_excerpt": readme,
        "url": meta.get("html_url"),
        "read_only": True,
    }
