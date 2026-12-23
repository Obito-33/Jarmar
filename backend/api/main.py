"""MODX v0.1 FastAPI application."""
from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from backend.ai.router import AIProviderError, chat_completion, get_model_status
from backend.database import init_db, save_conversation


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    init_db()
    yield


app = FastAPI(
    title="MODX Local Agent API",
    version="0.1.0",
    description="Local-first API foundation for the MODX personal AI workspace.",
    lifespan=lifespan,
)


# Allow only the local Vite development origin. The API itself must remain loopback-only.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=20000)
    conversation_id: str | None = Field(default=None, max_length=100)


class ChatResponse(BaseModel):
    conversation_id: str
    reply: str
    model: str


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "app": "MODX", "version": "0.1.0"}


@app.get("/api/models")
def models() -> dict[str, object]:
    return get_model_status()


@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    try:
        result = await chat_completion(request.message)
    except AIProviderError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    conversation_id = request.conversation_id or save_conversation(
        request.message, result["reply"]
    )
    return ChatResponse(
        conversation_id=conversation_id,
        reply=result["reply"],
        model=result["model"],
    )


@app.get("/")
def root() -> dict[str, str]:
    return {"name": "MODX", "docs": "/docs", "health": "/api/health"}
