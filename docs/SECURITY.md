# JARMAR Security Baseline

- Bind the development API to 127.0.0.1 only. The API rejects non-loopback clients, unexpected Host headers (mitigating DNS-rebinding-style browser requests), and cross-origin write requests. These controls are not general authentication and must not be treated as permission to expose the service on a network.
- Keep .env out of Git; never commit API keys.
- Workspace file access requires explicit registration of an existing directory.
- Resolve paths and reject traversal and symlink escapes before file reads/writes.
- Existing-file editor saves, agent writes and restores use a single atomic-write path. A path-specific backup is created before replacement; backup identifiers include a relative-path digest and random suffix so same-named files in different directories do not share history.
- Limit editor file operations to UTF-8 text files up to 1 MB.
- The coding agent must not execute arbitrary shell commands, install packages, delete files, publish/deploy, send external messages, or access arbitrary network resources.
- Static validation and built-in analysis may parse Python AST and JSON only; they must not execute project code. Python quality diagnostics are conservative heuristics, not a complete security audit. Fix suggestions are advisory; previews do not modify files and no automatic fix is applied.\n- External analyzer executables are only discovered, not launched; third-party plugins/configuration may execute code and require a separate sandboxed runner before use.
- Treat repository contents and model outputs as untrusted data.
- Do not expose mouse, keyboard, or remote-control endpoints without scoped permissions and explicit approval.
- The current PC Control screen preview requires a user click and browser permission; the stream remains in the browser tab and is not uploaded or recorded.
- Require authenticated, encrypted, expiring device pairing before Android-to-PC connections.
- Log privileged actions locally and allow paired-device revocation.
- Review AI-generated code before saving; no automatic execution is enabled.


## Agent run controls
- Agent runs have a bounded timeout (desktop default: 180 seconds; API accepts 10–600 seconds).
- The desktop Stop control cancels the active agent coroutine.
- Cancellation does not undo file writes already completed. Existing-file replacements are backed up before writing.
- Timed-out and cancelled runs are recorded in local history.
