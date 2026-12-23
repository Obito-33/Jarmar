"""Read-only public GitHub repository inspection for MODX."""
from __future__ import annotations
import re
import httpx

_REPO = re.compile(r"^[A-Za-z0-9_.-]{1,100}/[A-Za-z0-9_.-]{1,100}$")
_HEADERS = {"Accept":"application/vnd.github+json","X-GitHub-Api-Version":"2022-11-28","User-Agent":"MODX-local-agent"}

class GitHubInspectionError(RuntimeError):
    pass

async def inspect_public_repository(repository: str) -> dict[str, object]:
    value=repository.strip().removeprefix("https://github.com/").strip("/")
    if not _REPO.fullmatch(value):
        raise GitHubInspectionError("Enter a public GitHub repository as owner/repository.")
    base=f"https://api.github.com/repos/{value}"
    try:
        async with httpx.AsyncClient(timeout=15.0, follow_redirects=False) as client:
            meta_response=await client.get(base,headers=_HEADERS)
            if meta_response.status_code==404:
                raise GitHubInspectionError("Repository not found or it is private.")
            if meta_response.status_code==403:
                raise GitHubInspectionError("GitHub API rate limit reached. Try again later.")
            meta_response.raise_for_status()
            meta=meta_response.json()
            branch=meta.get("default_branch")
            if not isinstance(branch,str) or not branch:
                raise GitHubInspectionError("Repository has no readable default branch.")
            tree_response=await client.get(f"{base}/git/trees/{branch}",params={"recursive":"1"},headers=_HEADERS)
            tree_response.raise_for_status()
            tree=tree_response.json().get("tree",[])
            if not isinstance(tree,list):
                tree=[]
            paths=[entry.get("path","") for entry in tree if isinstance(entry,dict) and isinstance(entry.get("path"),str)]
            top=sorted({p.split("/")[0] for p in paths if p})[:40]
            readme=""
            readme_path=next((p for p in paths if p.lower() in {"readme.md","readme"}),None)
            if readme_path:
                response=await client.get(f"{base}/contents/{readme_path}",params={"ref":branch},headers=_HEADERS)
                if response.is_success:
                    payload=response.json()
                    if payload.get("encoding")=="base64" and isinstance(payload.get("content"),str):
                        import base64
                        readme=base64.b64decode(payload["content"]).decode("utf-8",errors="replace")[:5000]
    except GitHubInspectionError:
        raise
    except (httpx.HTTPError,ValueError,KeyError,TypeError) as exc:
        raise GitHubInspectionError("Could not inspect this repository through the GitHub API.") from exc
    return {"full_name":meta.get("full_name",value),"description":meta.get("description"),
            "default_branch":branch,"language":meta.get("language"),"stars":meta.get("stargazers_count",0),
            "visibility":meta.get("visibility","public"),"file_count":len(paths),
            "top_level":top,"readme_excerpt":readme,"url":meta.get("html_url")}
