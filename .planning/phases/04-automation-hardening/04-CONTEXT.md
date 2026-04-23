# Phase 4: Automation & Hardening - Context

**Gathered:** 2026-04-23
**Status:** Ready for planning

<domain>
## Phase Boundary

Integrate automatic challenge solving (Turnstile, reCAPTCHA) and finalize the CLI for production-grade agent workflows. This phase focuses on hands-off reliability when encountering bot detection.

</domain>

<decisions>
## Implementation Decisions

### Async/Sync Bridge (AnyIO)
- **D-01:** Use `anyio.from_thread.start_blocking_portal()` to bridge our sync `BrowserDriver` with the async `playwright-captcha` library.
- **D-02:** The portal lifecycle is managed within `BrowserDriver.launch()` and `BrowserDriver.close()`.

### Solve Trigger Policy
- **D-03:** Automatic "Look and Solve" check at the end of every `navigate()` and `execute_action()` call when `--solve-captcha` is enabled.
- **D-04:** Use a lightweight detection heuristic (max 2s) before committing to a full solve attempt.

### Robust Timeout Handling
- **D-05:** Implement additive timeouts: Captcha solving gets its own 60s window (configurable via `BYP_CAPTCHA_TIMEOUT`), separate from the standard 25s command timeout.
- **D-06:** Fail gracefully: If a solve fails or times out, return the failure status in JSON but still provide the current page snapshot/tree so the agent can diagnose the state.

### Error Reporting (JSON)
- **D-07:** Standardize a `captcha` status block in all CLI JSON output with `status`, `type`, `solve_time_ms`, and `error` fields.

### the agent's Discretion
- Exact selection of playwright-captcha solver parameters (e.g. `wait_until`).
- Logging verbosity for solver internal steps.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Captcha Solving
- `https://pypi.org/project/playwright-captcha/` — Library for automatic challenge solving.
- `https://github.com/daijro/camoufox` — Upstream engine handled by `BrowserDriver`.

### Async Bridge
- `https://anyio.readthedocs.io/en/stable/threads.html#running-async-code-from-a-worker-thread` — Documentation for `BlockingPortal`.

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `src/byp/engine/driver.py`: `BrowserDriver` class contains the stubbed `_solve_pending_captchas` method ready for implementation.
- `src/byp/cli/main.py`: CLI commands already have the `--solve-captcha` flag wired and passed to the driver.

### Established Patterns
- **Sync Orchestration**: The project uses a synchronous wrapper around Playwright/Camoufox.
- **JSON First**: All CLI output is optimized for AI consumption via `--json`.

### Integration Points
- `BrowserDriver.launch()`: Entry point for AnyIO portal initialization.
- `BrowserDriver._solve_pending_captchas()`: Implementation of the solving bridge.

</code_context>

<specifics>
## Specific Ideas

- "I want it to be robust—if captcha fails, don't just crash, show me the page so I know I'm blocked."
- Use AnyIO for the bridge instead of bare asyncio to maintain consistency with the project's high-level async goals.

</specifics>

<deferred>
## Deferred Ideas

- **Manual Solve Override**: Allow users to manually solve via headful mode if automated solving fails (Defer to v0.2).
- **Custom Solve Scripts**: Support for user-provided javascript solve heuristics (Defer to backlog).

</deferred>

---

*Phase: 04-automation-hardening*
*Context gathered: 2026-04-23*
