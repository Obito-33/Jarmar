"""JARMAR local-first FastAPI application."""
from __future__ import annotations

import asyncio
import ipaddress
import uuid
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from backend.ai.router import AIProviderError, chat_completion, get_model_status
from backend.agent import run_task, validate_project
from backend.analyzers import discover_analyzers
from backend.static_analysis import analyze_project
from backend.database import init_db, list_agent_runs, list_workspaces, save_agent_run, save_conversation
from backend.github import GitHubInspectionError, inspect_public_repository, list_public_branches
from backend.languages import check_toolchains, detect_languages, get_language, list_languages
from backend.language_servers import discover_language_servers
from backend.toolchain_probe import probe_toolchains
from backend.workspaces import WorkspaceError, list_backups, list_files, read_file, register, restore_backup, write_file


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    init_db()
    yield


app = FastAPI(
    title="JARMAR Local Agent API",
    version="0.3.0",
    description="Local-first personal AI workspace API.",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173", "http://localhost:5173", "http://127.0.0.1:8765", "http://localhost:8765"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT"],
    allow_headers=["Content-Type"],
)


class LocalOnlyMiddleware(BaseHTTPMiddleware):
    """Reject non-loopback clients, unexpected Host headers and cross-site writes."""

    allowed_hosts = {"127.0.0.1", "localhost", "::1", "testserver"}
    allowed_origins = {
        "http://127.0.0.1:5173", "http://localhost:5173",
        "http://127.0.0.1:8765", "http://localhost:8765",
    }
    write_methods = {"POST", "PUT", "PATCH", "DELETE"}

    async def dispatch(self, request: Request, call_next):
        host = (request.url.hostname or "").lower().strip("[]")
        if host not in self.allowed_hosts:
            return JSONResponse({"detail": "JARMAR API accepts localhost requests only."}, status_code=403)
        client_host = request.client.host if request.client else ""
        if client_host not in {"testclient", "testserver"}:
            try:
                if not ipaddress.ip_address(client_host).is_loopback:
                    return JSONResponse({"detail": "Remote access is disabled; use this PC."}, status_code=403)
            except ValueError:
                return JSONResponse({"detail": "Unrecognized client address."}, status_code=403)
        origin = request.headers.get("origin")
        if request.method in self.write_methods and origin and origin not in self.allowed_origins:
            return JSONResponse({"detail": "Cross-origin write requests are blocked."}, status_code=403)
        return await call_next(request)


app.add_middleware(LocalOnlyMiddleware)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=20000)
    conversation_id: str | None = Field(default=None, max_length=100)
    provider_id: str | None = Field(default=None, max_length=100)


class WorkspaceRequest(BaseModel):
    name: str | None = Field(default=None, max_length=80)
    path: str = Field(min_length=1, max_length=2000)


class FileWriteRequest(BaseModel):
    content: str = Field(max_length=1_000_000)


class AgentTaskRequest(BaseModel):
    workspace_id: str = Field(min_length=1, max_length=100)
    task: str = Field(min_length=1, max_length=12000)
    provider_id: str | None = Field(default=None, max_length=100)
    run_id: str | None = Field(default=None, max_length=64)
    timeout_seconds: int = Field(default=180, ge=10, le=600)


ACTIVE_AGENT_RUNS: dict[str, asyncio.Task] = {}


class LanguageDetectRequest(BaseModel):
    paths: list[str] = Field(default_factory=list, max_length=5000)


class LanguageToolchainRequest(BaseModel):
    language_ids: list[str] = Field(default_factory=list, max_length=26)


class BackupRestoreRequest(BaseModel):
    backup_id: str = Field(min_length=1, max_length=300)


class GitHubRequest(BaseModel):
    repository: str = Field(min_length=3, max_length=220)
    branch: str | None = Field(default=None, max_length=255)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "app": "JARMAR", "version": "0.3.0"}


@app.get("/api/languages")
def languages() -> dict[str, object]:
    """List language metadata; local compiler availability is not implied."""
    return list_languages()


@app.get("/api/languages/toolchains")
def language_toolchains() -> dict[str, object]:
    """Check known compiler/tool names on the backend PATH without executing them."""
    return check_toolchains()


@app.post("/api/languages/toolchains/check")
def language_toolchains_check(request: LanguageToolchainRequest) -> dict[str, object]:
    try:
        return check_toolchains(request.language_ids or None)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/api/languages/toolchains/probe")
def language_toolchains_probe(request: LanguageToolchainRequest) -> dict[str, object]:
    """Run fixed, bounded version probes for selected installed toolchains."""
    try:
        return probe_toolchains(request.language_ids or None)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/api/languages/analyzers")
def language_analyzers() -> dict[str, object]:
    """Discover fixed static-analysis tool candidates on PATH without launching them."""
    return discover_analyzers()


@app.post("/api/languages/analyzers/check")
def language_analyzers_check(request: LanguageToolchainRequest) -> dict[str, object]:
    try:
        return discover_analyzers(request.language_ids or None)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/api/languages/servers")
def language_servers() -> dict[str, object]:
    """Discover common LSP executables on PATH without launching them."""
    return discover_language_servers()


@app.post("/api/languages/servers/check")
def language_servers_check(request: LanguageToolchainRequest) -> dict[str, object]:
    try:
        return discover_language_servers(request.language_ids or None)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/api/languages/{language_id}")
def language_detail(language_id: str) -> dict[str, object]:
    result = get_language(language_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Unknown language ID.")
    return result


@app.post("/api/languages/detect")
def language_detect(request: LanguageDetectRequest) -> dict[str, object]:
    return detect_languages(request.paths)


@app.get("/api/models")
def models() -> dict[str, object]:
    return get_model_status()


@app.post("/api/chat")
async def chat(request: ChatRequest) -> dict[str, str]:
    try:
        result = await chat_completion(request.message, request.provider_id)
    except AIProviderError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    conversation_id = request.conversation_id or save_conversation(
        request.message, result["reply"]
    )
    return {
        "conversation_id": conversation_id,
        "reply": result["reply"],
        "model": result["model"],
    }


@app.post("/api/agent/run")
async def agent_run(request: AgentTaskRequest) -> dict[str, object]:
    run_id = request.run_id or str(uuid.uuid4())
    if run_id in ACTIVE_AGENT_RUNS:
        raise HTTPException(status_code=409, detail="That agent run ID is already active.")
    task = asyncio.create_task(run_task(request.workspace_id, request.task, request.provider_id))
    ACTIVE_AGENT_RUNS[run_id] = task
    try:
        result = await asyncio.wait_for(task, timeout=request.timeout_seconds)
        result["run_id"] = save_agent_run(request.workspace_id, request.task, result)
        return result
    except asyncio.TimeoutError:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)
        result = {
            "status": "timed_out",
            "final": f"Stopped after {request.timeout_seconds} seconds. Any earlier file changes remain saved with backups where applicable.",
            "steps": [],
            "model": None,
        }
        result["run_id"] = save_agent_run(request.workspace_id, request.task, result)
        return result
    except asyncio.CancelledError:
        result = {
            "status": "cancelled",
            "final": "Run stopped by user. Any earlier file changes remain saved with backups where applicable.",
            "steps": [],
            "model": None,
        }
        result["run_id"] = save_agent_run(request.workspace_id, request.task, result)
        return result
    except AIProviderError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    finally:
        ACTIVE_AGENT_RUNS.pop(run_id, None)


@app.post("/api/agent/cancel/{run_id}")
async def cancel_agent_run(run_id: str) -> dict[str, str]:
    task = ACTIVE_AGENT_RUNS.get(run_id)
    if task is None or task.done():
        raise HTTPException(status_code=404, detail="No active agent run with that ID.")
    task.cancel()
    return {"status": "cancellation_requested", "run_id": run_id}


@app.get("/api/agent/history")
def agent_history(limit: int = Query(default=30, ge=1, le=100)) -> list[dict[str, object]]:
    return list_agent_runs(limit)


@app.get("/api/github/branches")
async def github_branches(repository: str = Query(min_length=3, max_length=220)) -> dict[str, object]:
    try:
        return await list_public_branches(repository)
    except GitHubInspectionError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/github/analyze")
async def github_analyze(request: GitHubRequest) -> dict[str, object]:
    try:
        return await inspect_public_repository(request.repository, request.branch)
    except GitHubInspectionError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/workspaces/{workspace_id}/analyze")
def analyze_workspace(workspace_id: str) -> dict[str, object]:
    try:
        return analyze_project(workspace_id)
    except WorkspaceError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/workspaces/{workspace_id}/validate")
def validate_workspace(workspace_id: str) -> dict[str, object]:
    try:
        return validate_project(workspace_id)
    except WorkspaceError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc



@app.get("/api/workspaces/{workspace_id}/backups")
def workspace_backups(workspace_id: str, path: str = Query(min_length=1, max_length=2000)) -> list[dict[str, str]]:
    try:
        return list_backups(workspace_id, path)
    except WorkspaceError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/workspaces/{workspace_id}/restore")
def workspace_restore(workspace_id: str, path: str = Query(min_length=1, max_length=2000),
                       request: BackupRestoreRequest = ...) -> dict[str, str]:
    try:
        return restore_backup(workspace_id, path, request.backup_id)
    except WorkspaceError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/workspaces")
def workspaces() -> list[dict[str, str]]:
    return list_workspaces()


@app.post("/api/workspaces", status_code=201)
def create_workspace(request: WorkspaceRequest) -> dict[str, str]:
    try:
        return register(request.path, request.name)
    except WorkspaceError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        if "UNIQUE constraint" in str(exc):
            raise HTTPException(
                status_code=409, detail="This folder is already registered."
            ) from exc
        raise


@app.get("/api/workspaces/{workspace_id}/files")
def workspace_files(
    workspace_id: str, path: str = Query(default="", max_length=2000)
) -> dict[str, object]:
    try:
        return list_files(workspace_id, path)
    except WorkspaceError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/workspaces/{workspace_id}/file")
def workspace_file(
    workspace_id: str, path: str = Query(min_length=1, max_length=2000)
) -> dict[str, str]:
    try:
        return read_file(workspace_id, path)
    except WorkspaceError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.put("/api/workspaces/{workspace_id}/file")
def save_workspace_file(
    workspace_id: str,
    path: str = Query(min_length=1, max_length=2000),
    request: FileWriteRequest = ...,
) -> dict[str, str]:
    try:
        return write_file(workspace_id, path, request.content)
    except WorkspaceError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/")
def root() -> dict[str, str]:
    return {"name": "JARMAR", "docs": "/docs", "health": "/api/health"}
