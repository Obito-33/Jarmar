# JARMAR Master Build Plan

JARMAR is designed as one local-first agent with one goal box and a bounded tool router. A module is considered implemented only when its backend, UI, permissions, and tests exist.

## Implemented foundation

- Local FastAPI service and React desktop interface.
- OpenAI-compatible model profiles, including local model servers; secrets remain in the local environment.
- Explicitly registered workspace folders, safe text-file browsing and editing.
- One-shot coding loop with bounded steps, path checks, file backups, public GitHub branch inspection, local task history, configurable timeouts and user cancellation.
- CI for backend tests and desktop TypeScript/Vite builds.
- PC Control first milestone: browser-mediated screen preview started by an explicit click, browser permission picker, visible preview and stop control; no upload, recording or input injection.

## Programming language intelligence — first milestone implemented
- Catalogue metadata for the 26 requested languages, including file extensions, categories, paradigms and common toolchains.
- API endpoints to list languages, inspect one language, and infer languages from project file extensions.
- Coding-agent system guidance to understand Tamil/Tanglish/English when supported by the chosen model, inspect manifests, prefer idiomatic code, and report unavailable toolchains or tests not run.
- Automated tests for catalogue coverage, extension detection and ambiguous `.m` files.
- Implemented: safe PATH-only toolchain discovery, manifest-aware source/project detection, and structured beginner/intermediate/advanced/expert learning paths for all 26 profiles.
- Implemented: PATH-only discovery of common LSP server executables for all 26 language profiles. This reports candidates and availability without launching servers.
- Implemented: explicit POST endpoint for fixed, bounded compiler/tool version probes across the 26 profiles. It uses a hard-coded executable/argument map, no shell, a 3-second timeout, and does not run project code or install tools. It is opt-in rather than part of page load.
- Implemented: PATH-only discovery of static-analysis tool candidates for all 26 language profiles, with per-language available/missing status. Discovery never launches or installs analyzers.\n- Implemented: non-executing built-in project analysis for Python, JSON, HTML, CSS, JavaScript and TypeScript in registered workspaces. JavaScript/TypeScript checks are lexical delimiter/string/comment checks, not full parsers. Python checks report syntax errors, bare except blocks, dynamic eval/exec calls and mutable default arguments; JSON is parsed safely; HTML checks conservative tag nesting; CSS checks delimiter, string and comment balance. Diagnostics include review guidance and a narrow before/after preview for bare-except handling. Suggestions are never applied automatically. Desktop exposes an Analyze code safely action. Other languages are explicitly reported as not yet analyzed by the built-in engine.
- Still pending: actual LSP client/session integration, full JavaScript/TypeScript parsers, additional language parsers and analyzer execution with safe per-tool argument profiles, documentation retrieval, and approval-gated project build/test runners.

## Remaining build sequence

### 1. Reliable agent core
- Explicit plan and result objects, task cancellation and timeouts, and persistent audit records — cancellation and bounded timeout are implemented; retry policy and live progress events remain.
- Read-only tools before write tools; generated patch preview and rollback.
- Test/lint commands only from a fixed allow-list, with no arbitrary shell string execution.
- Model capability profiles and provider health checks.

### 2. GitHub workspace
- Public repository metadata, branch listing/selection, selected-branch tree and README inspection — implemented read-only.
- Authenticated private repository support through a locally stored GitHub App/device authorization flow.
- Patch generation, diff review, commit creation, and pull-request creation.
- Never push or merge without clear user approval.

### 3. PC companion
- Local desktop companion with visible status and explicit screen-capture permission — browser-mediated local preview implemented.
- User-approved, bounded mouse/keyboard action batches, app/window allow-lists, emergency stop, and action log.
- No hidden monitoring, keystroke logging, credential entry, or unattended destructive actions.

### 4. Android companion
- Native Android app with QR pairing, one-time expiring pairing codes, device identity, encrypted transport, revocation, and local-network discovery.
- Bind mobile access only after authentication and encryption are complete; never expose an unauthenticated LAN API.
- Phone-side permission prompts for notifications, microphone, and other platform capabilities.

### 5. Automation engine
- Reusable multi-step workflows, schedules, triggers, resumable runs, and progress view.
- Safe actions can run under a saved scope; account/device/publication/destructive actions remain approval-gated.
- Local activity log, undo where possible, pause, and cancel.

### 6. Release quality
- Windows desktop packaging, Android APK debug build, installer/update flow, backup/restore, and clean uninstall.
- Automated unit, API, security, and UI tests on every change.

## Non-negotiable security rules

- Backend binds to 127.0.0.1 by default.
- Only registered workspaces are accessible.
- Credentials stay in environment variables or OS secure storage, never browser local storage.
- Model output and repository files are untrusted input.
- No arbitrary shell execution or unrestricted filesystem access.
- Destructive, external, account, and device actions require scoped permission and visible approval.
