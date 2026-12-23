# MODX Security Baseline

- Bind the development API to 127.0.0.1 only.
- Keep .env out of Git; never commit API keys.
- Do not expose shell, unrestricted filesystem writes, mouse, keyboard, or screen-control endpoints without scoped permissions and explicit user approval.
- Treat repository contents and model outputs as untrusted data.
- Require authenticated, encrypted, expiring device pairing before Android-to-PC connections.
- Log privileged actions locally and allow paired-device revocation.
