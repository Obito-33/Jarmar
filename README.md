# JARMAR — One-Shot Local AI Agent

JARMAR is a localhost-first personal AI workspace combining an authorized AI provider or local model server with a desktop interface and scoped local project tools.

## Current milestone — v0.3
- FastAPI backend, SQLite persistence and OpenAI-compatible chat.
- React/Vite desktop dashboard.
- Local workspace registration, file explorer, UTF-8 editor and save.
- Path traversal and symlink-escape protection.
- API credentials remain in local environment variables and are never returned to the UI.
- Multiple OpenAI-compatible model profiles with a desktop selector; credentials remain local.
- One-shot agent runner: one goal triggers bounded inspect/search/read/write steps and returns a completion report; existing files receive timestamped backups.

## Requirements
- Python 3.11+
- Node.js 20+
- An authorized OpenAI-compatible endpoint or local model server.

## Run on Windows
Backend terminal, from repository root:
```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e .
Copy-Item .env.example .env
uvicorn backend.api.main:app --host 127.0.0.1 --port 8765
```
Desktop terminal:
```powershell
cd apps/desktop
npm install
npm run dev
```
Open http://127.0.0.1:5173. Configure your provider in the local .env file. In Coding Agent, register a project using its absolute folder path.

## Security
- API binds to loopback only.
- Only explicitly registered folders can be browsed or edited.
- No arbitrary shell execution, file deletion, mouse/keyboard automation, screen capture or remote-control endpoint is enabled. The one-shot agent can only read/search/create/update text files inside a folder you explicitly register; replacements get a local backup.
- Android pairing requires authenticated, encrypted, expiring sessions before network access.
- Review AI-generated code before saving it.

## Roadmap
1. Core backend, chat, persistence and desktop dashboard — foundation implemented.
2. Local project explorer and editor — foundation implemented.
3. AI code suggestions with diff preview and explicit apply.
5. GitHub repository analysis — public read-only inspection implemented; private repos and write workflows pending.
6. Permission-gated PC automation.
7. Android app and secure device pairing.
8. Audited automation and release packaging.

JARMAR is under active development; this is not full Codex feature parity.
