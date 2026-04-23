# Architecture: byp

This document details the architectural approach for `byp` regarding persistent browser sessions, stealth automation, and stable element mapping.

## 1. Session Persistence (XDG Storage)

`byp` uses [Camoufox](https://camoufox.com/) in persistent mode to handle cookies, localStorage, IndexedDB, and browser profiles. Persistence is tied to named sessions.

### Storage Locations
Following the XDG Base Directory Specification via `platformdirs`:
- **Data Root:** `~/.local/share/byp/sessions/` (Linux) or `~/Library/Application Support/byp/sessions/` (macOS).
- **Session Path:** `{DATA_ROOT}/{session_name}/`.
- **Cache Path:** `~/.cache/byp/` for temporary downloads or browser binaries.

### Security Implementation
- **Permissions:** Session directories are enforced with `0700` (drwx------) permissions to prevent unauthorized access to session data (cookies/tokens).
- **Persistence:** Configuration (like proxy settings) is persisted in `config.json` within the session directory, protected by file locking (`fcntl`).

---

## 2. Stealth Automation Heuristics

`byp` implements several patterns to bypass advanced bot detection systems (Cloudflare, Akamai, Datadome).

### Engine Hardening (Camoufox)
- **Engine Patching:** Uses Camoufox's kernel-level stealth patches.
- **UA Consistency:** Verifies that `navigator.userAgent` remains consistent between engine patches and browser headers.
- **DNS Leak Protection:** Enforces `network.proxy.socks_remote_dns` for SOCKS5 proxies to ensure DNS queries do not bypass the proxy.

### Human-like Interaction
- **Press Sequentially:** Actions like `type` use Playwright's `press_sequentially` to simulate human typing cadence rather than instant value setting.
- **DOM Stability:** The `wait_for_stable_dom` heuristic ensures the accessibility tree has stabilized (quiescence) before taking snapshots or performing actions, reducing detection from "too fast" interactions.

---

## 3. Stable Element Mapping (@eN)

To support AI agents, `byp` maps the Accessibility Tree to stable shorthand references (`@e1`, `@e2`).

### Discovery & Mapping
1. **Aria Snapshot:** Captures the page's accessibility tree using Playwright's `aria_snapshot`.
2. **Interactive Role Filtering:** Elements with roles like `button`, `link`, `textbox`, `checkbox` are assigned sequential `@eN` references during a depth-first walk of the tree.
3. **Iframe Stitching:** Accessibility trees from nested iframes are recursively captured and stitched into the parent tree, providing a unified interaction surface.
4. **Resolution:** The `execute_action` command resolves `@eN` refs back to Playwright locators using a persisted `last_snapshot.json` mapping.

### Staleness Protection
- **Visibility Checks:** Before an action, the driver verifies the element is still visible and has a count of exactly 1, preventing "ghost" clicks on stale DOM nodes.

---

## 4. Performance & Telemetry

- **Optimized Screenshots:** Supports JPEG quality reduction and CSS-level scaling to minimize memory and bandwidth usage for AI consumption.
- **Telemetry Manager:** Records captcha solve times, outcomes, and latencies to `telemetry.jsonl` using robust `orjson` serialization.
- **Sync/Async Bridge:** Uses `anyio` thread-offloading to run asynchronous captcha solvers (like `playwright-captcha`) within a synchronous driver context, avoiding event loop deadlocks.

---

## 5. Component Boundaries

| Component | Responsibility |
|-----------|----------------|
| **SessionManager** | Resolves XDG paths; manages `user_data_dir` lifecycle; persists config. |
| **BrowserDriver** | Orchestrates Camoufox lifecycle, stealth flags, and action execution. |
| **AriaTreeProcessor** | Parses and stitches `aria_snapshot` YAML into JSON trees with @eN refs. |
| **TelemetryManager** | Handles structured logging of performance and security events. |
| **CLI (Typer)** | Provides the human/agent interface with JSON support. |
