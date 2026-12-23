# MODX — Personal Local AI Agent

MODX is a localhost-first personal AI workspace for coding, project analysis, and computer-assisted workflows. The project is being built in small, testable milestones.

## v0.1 scope
- FastAPI backend with a health endpoint.
- Model configuration through environment variables (no API keys committed).
- OpenAI-compatible chat endpoint for an authorized API provider or local model server.
- SQLite conversation storage.
- Desktop and Android clients are planned; they are not implemented in this milestone.

## Repository layout
```
apps/
  desktop/       # Desktop UI (planned)
  mobile/        # Android client (planned)
backend/
  api/           # FastAPI routes
  ai/            # Provider adapter and model routing
  database/      # SQLite persistence
docs/
scripts/
tests/
```

## Requirements
- Python 3.11+
- An authorized OpenAI-compatible API endpoint, or a local model server exposing the same chat-completions API.

## Run the backend
1. Create and activate a virtual environment.
2. Install dependencies: `pip install -e .`
3. Copy `.env.example` to `.env` and configure the provider.
4. Start the server: `uvicorn backend.api.main:app --host 127.0.0.1 --port 8765`
5. Open `http://127.0.0.1:8765/docs`.

By default, the API binds to loopback only. Do not expose it to your LAN or the public internet without implementing authenticated device pairing.

## Configuration
See `.env.example`. Keep real credentials in your local `.env` file. Never commit API keys, passwords, tokens, or private user data.

## Security principles
- Localhost-only by default.
- Provider credentials are read from environment variables.
- No arbitrary shell or desktop-control endpoint is exposed in v0.1.
- Later computer-control features must use explicit permissions, scoped actions, and confirmation for destructive operations.

## Roadmap
1. Core API, model configuration, chat, and persistence.
2. Desktop dashboard and project workspace.
3. Repository indexing and code analysis.
4. Permission-gated desktop automation.
5. Android app and authenticated device pairing.
6. PC/mobile task coordination.

## Status
Early development. v0.1 is a backend foundation, not a complete Codex replacement.
