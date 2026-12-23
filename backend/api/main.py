"""JARMAR local-first FastAPI application."""
from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from backend.ai.router import AIProviderError, chat_completion, get_model_status
from backend.agent import run_task, validate_project
from backend.database import init_db, list_agent_runs, list_workspaces, save_agent_run, save_conversation
from backend.github import GitHubInspectionError, inspect_public_repository, list_public_branches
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
    allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT"],
    allow_headers=["Content-Type"],
)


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


class BackupRestoreRequest(BaseModel):
    backup_id: str = Field(min_length=1, max_length=300)


class GitHubRequest(BaseModel):
    repository: str = Field(min_length=3, max_length=220)
    branch: str | None = Field(default=None, max_length=255)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "app": "JARMAR", "version": "0.3.0"}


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
    try:
        result = await run_task(request.workspace_id, request.task, request.provider_id)
        result["run_id"] = save_agent_run(request.workspace_id, request.task, result)
        return result
    except AIProviderError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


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
