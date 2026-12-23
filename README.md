# JARMAR — One-Shot Local AI Agent

JARMAR is a localhost-first personal AI workspace combining authorized AI providers or a local model server with a desktop interface and scoped local project tools. The primary deployment target is one Windows PC; a separate server is optional, not required.

## Current milestone — v0.5
- FastAPI backend, SQLite persistence and OpenAI-compatible chat.
- React/Vite desktop dashboard.
- Local workspace registration, file explorer, UTF-8 editor and save.
- Path traversal and symlink-escape protection.
- Multiple OpenAI-compatible model profiles with credentials kept in local environment variables.
- One-shot agent runner with bounded inspect/search/read/write steps, persistent run history, user cancellation, a 180-second desktop default timeout (API-configurable from 10–600 seconds), and collision-resistant, path-specific backups before replacements. Editor saves, agent writes and restores share the same atomic save path.
- Public GitHub repository metadata, branch listing/selection, tree and README inspection (read-only).
- Non-executing static checks for Python, JSON, HTML, CSS, JavaScript and TypeScript files in registered workspaces.
- Editor change preview, per-file backup history and explicit restore; restoring a version first preserves the current file as another backup.

## Programming language intelligence
- A 26-language catalogue covers Python, C, Java, C++, C#, JavaScript, R, SQL, Rust, PHP, Visual Basic, Go, TypeScript, Swift, Kotlin, Ruby, Dart, MATLAB, Fortran, Delphi/Object Pascal, HTML, CSS, Shell/Bash, Perl, Lua and Haskell. Every profile includes beginner, intermediate, advanced and expert learning topics, manifest-aware project detection, and PATH-only toolchain availability checks.
- API: `GET /api/languages`, `GET /api/languages/{language_id}`, `POST /api/languages/detect`, `GET /api/languages/toolchains`, `POST /api/languages/toolchains/check`, `GET /api/languages/servers`, `POST /api/languages/servers/check`, `GET /api/languages/analyzers`, and `POST /api/languages/analyzers/check`. Detection uses source extensions and common project manifests. Toolchain, LSP and static-analyzer discovery only look up fixed executable names on PATH; they do not run compilers, analyzers or language servers.
- The coding agent receives language-aware instructions: understand supported Tamil/Tanglish/English input through the selected model, choose idiomatic project-native approaches, and disclose missing toolchains or tests not run.
- This catalogue does not mean every compiler/SDK is installed or that perfect proficiency is guaranteed. Actual language depth depends on the selected AI model, current documentation, and available local toolchains.

## Requirements
- Python 3.11+
- Node.js 20+
- An authorized OpenAI-compatible endpoint or local model server.

## Check your Windows PC before first launch
Run `powershell -NoProfile -ExecutionPolicy Bypass -File .\\scripts\\Check-JARMAR-Host.ps1` from the repository root. This read-only check reports Windows, RAM, Python, Node.js/npm, display adapters and free disk space; it does not install software or transmit device information. It is a compatibility inventory, not a benchmark or a guarantee that a particular local AI model fits in GPU memory.

## Run on Windows (one-click local launcher)
From the repository root, double-click `scripts\\start-jarmar.bat` or run `powershell -ExecutionPolicy Bypass -File .\\scripts\\Start-JARMAR.ps1`. The first launch creates `.venv`, installs backend dependencies and installs desktop npm dependencies if missing. Later launches reuse them. The launcher starts both services on loopback, waits for readiness, and writes logs/PIDs to the ignored `.jarmar-runtime` folder. Open http://127.0.0.1:5173. To stop only launcher-owned processes, run `powershell -ExecutionPolicy Bypass -File .\\scripts\\Stop-JARMAR.ps1`.

Manual setup remains available:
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
Open http://127.0.0.1:5173. Configure a provider in the local .env file. In Coding Agent, register a project using its absolute folder path.

## Security
- The launcher binds the API to loopback only. The API also rejects non-loopback clients, unexpected Host headers and cross-origin write requests. These are local-development protections, not a substitute for authentication if deployment architecture changes.
- Only explicitly registered folders can be browsed or edited.
- The one-shot agent can read/search/create/update text files inside a registered folder; every replacement gets a collision-resistant backup keyed to its workspace-relative path. Editor saves and restores use the same backup and atomic-write implementation. Runs have a bounded timeout and can be stopped from the desktop UI; stopping does not automatically roll back earlier completed writes.
- Static analysis checks Python syntax and selected patterns, JSON syntax, conservative HTML tag nesting, CSS structure, and JavaScript/TypeScript delimiters, strings and comments. It never executes project code.
- No arbitrary shell execution, package installation, file deletion, mouse/keyboard automation or remote-control endpoint is enabled. The PC Control panel supports only an explicit browser-mediated local screen preview; it does not upload or record the stream.
- Android pairing requires authenticated, encrypted, expiring sessions before network access.
- Review AI-generated code before saving it.

## Roadmap
1. Core backend, chat, persistence and desktop dashboard — foundation implemented.
2. Local project explorer and editor — foundation implemented.
3. Non-executing Python/JSON/HTML/CSS/JavaScript/TypeScript static checks — implemented (JS/TS lexical checks only).
4. Editor preview and backup restore — implemented.
5. GitHub repository analysis — public read-only inspection with branch selection implemented; private repos and write workflows pending.
6. Diff preview and explicit apply — pending.
7. Permission-gated PC automation — local user-triggered screen preview implemented; AI interpretation and input automation pending.
8. Android app and secure device pairing — pending.
9. Audited automation and release packaging — pending.
10. Windows local start/stop launcher with readiness checks and logs — implemented.

JARMAR is under active development; this is not full Codex feature parity.


### Static code analysis coverage

JARMAR's built-in non-executing analyzer currently checks Python, JSON, HTML, CSS, JavaScript and TypeScript in registered workspaces. HTML checks conservative tag nesting; CSS checks balanced delimiters and terminated strings/comments. Findings are advisory only: JARMAR does not auto-edit files or execute project code. JavaScript/TypeScript checks are conservative lexical checks for delimiters, strings and comments, not full language parsers; the other language profiles still require dedicated parsers/analyzers.
