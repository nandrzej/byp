# External Integrations

**Analysis Date:** 2026-04-23

## APIs & External Services

**Browser Automation:**
- Camoufox - Stealth-hardened browser engine for bypassing bot detection.
  - SDK/Client: `camoufox`
  - Implementation: `src/byp/engine/driver.py`

**Captcha Solving:**
- Playwright Captcha - Integrates with various solvers to bypass captchas.
  - SDK/Client: `playwright-captcha`
  - Implementation: `src/byp/engine/driver.py`

## Data Storage

**Databases:**
- None (Filesystem-based persistence)

**File Storage:**
- Local filesystem - Uses XDG Base Directory Specification for persistent sessions.
  - Path: `~/.local/share/byp/sessions/` (Linux) or `~/Library/Application Support/byp/sessions/` (macOS).
  - Client: `pathlib`, `platformdirs`
  - Implementation: `src/byp/session/manager.py`

**Caching:**
- Local filesystem - XDG Cache directory via `platformdirs`.
  - Path: `~/.cache/byp/`
  - Implementation: `src/byp/session/manager.py`

## Authentication & Identity

**Auth Provider:**
- Session-based persistence - Cookies, localStorage, and IndexedDB are persisted within Camoufox profiles.
  - Implementation: Managed by `SessionManager` in `src/byp/session/manager.py`.

## Monitoring & Observability

**Error Tracking:**
- None detected.

**Logs:**
- Structured Logging - Uses Python's `logging` module and `orjson` for telemetry.
  - Implementation: `src/byp/core/telemetry.py`

## CI/CD & Deployment

**Hosting:**
- Not specified (Local automation tool focus).

**CI Pipeline:**
- Not detected in root.

## Environment Configuration

**Required env vars:**
- `PROXY_URL` (optional) - Overrides session-level proxy settings.

**Secrets location:**
- Not stored in codebase; persisted in session `config.json` files if provided via CLI.

## Webhooks & Callbacks

**Incoming:**
- None.

**Outgoing:**
- None.

---

*Integration audit: 2026-04-23*
