# Requirements: byp

**Defined:** 2026-04-21
**Core Value:** `byp` provides a stable, machine-readable interface for browser automation that bypasses bot detection and captchas without requiring custom logic in the automation script.

## v1 Requirements

### Session & Environment
- [x] **SESS-01**: User can create and manage named, persistent browser sessions.
- [x] **SESS-02**: Session state (cookies, localStorage) is stored in standard XDG Cache/Data directories.
- [ ] **SESS-03**: Proxy support for sessions (HTTP/SOCKS5).

### Navigation & Stealth
- [x] **NAV-01**: User can navigate to URLs with Camoufox anti-detection engine active.
- [ ] **NAV-02**: User can toggle between headless and headful modes.
- [x] **NAV-03**: Automatic User-Agent consistency with engine patching.

### Agent Vision (Snapshots)
- [ ] **VIS-01**: User can capture Accessibility Tree snapshots for AI consumption.
- [ ] **VIS-02**: User can label interactive elements with stable `@eN` references.
- [x] **VIS-03
**: User can capture screen images (PNG) of the current page.

### Action Orchestration
- [x] **ACT-01
**: User can perform basic actions (`click`, `type`, `fill`, `hover`) using `@eN` refs.
- [x] **ACT-02
**: Automatic captcha/challenge solving (Turnstile, reCAPTCHA) during navigation and actions.
- [ ] **ACT-03**: Machine-readable JSON output for all commands via `--json` flag.

## v2 Requirements (Deferred)
- **MCP-01**: Model Context Protocol (MCP) server for direct agent integration.
- **HAR-01**: Network HAR recording and analysis.
- **TAB-01**: Multi-tab management within a single session.
- **DRAG-01**: Support for drag-and-drop interactions.

## Out of Scope
| Feature | Reason |
|---------|--------|
| Custom browser engine | Design mandate: delegate to Camoufox/upstream. |
| Built-in captcha logic | Design mandate: delegate to playwright-captcha/upstream. |
| Auth Vault | Beyond v0.1 scope; use sessions for persistence. |
| Remote Browser support | Focus on local headless/headful execution for v0.1. |

## Traceability
| Requirement | Phase | Status |
|-------------|-------|--------|
| SESS-01 | Phase 6 | Pending |
| SESS-02 | Phase 1 | ✓ DONE |
| SESS-03 | Phase 3 | Pending |
| NAV-01 | Phase 6 | Pending |
| NAV-02 | Phase 3 | Pending |
| NAV-03 | Phase 1 | ✓ DONE |
| VIS-01 | Phase 6 | Pending |
| VIS-02 | Phase 6 | Pending |
| VIS-03 | Phase 5 | Pending |
| ACT-01 | Phase 5 | Pending |
| ACT-02 | Phase 4 | Pending |
| ACT-03 | Phase 2 | Pending |

**Coverage:**
- v1 requirements: 12 total
- Mapped to phases: 12
- Unmapped: 0 ✓

---
*Requirements defined: 2026-04-21*
*Last updated: 2026-04-21 after Phase 1 verification*
