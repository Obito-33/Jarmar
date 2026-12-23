# MODX Security Baseline

- Bind the development API to 127.0.0.1 only.
- Keep .env out of Git; never commit API keys.
- Workspace file access requires explicit registration of an existing folder.
- Resolve paths and reject traversal or symlink escapes before file reads/writes.
- Limit editor file operations to UTF-8 text files up to 1 MB.
- Do not expose shell, unrestricted filesystem writes, mouse, keyboard or screen-control endpoints without scoped permissions and explicit approval.
- Treat repository contents and model outputs as untrusted data.
- Require authenticated, encrypted, expiring device pairing before Android-to-PC connections.
- Log privileged actions locally and allow paired-device revocation.
- Review AI-generated code before saving; no automatic execution is enabled.
