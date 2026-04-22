# Phase 03: Stealth & Persistence Hardening - Validation

**Created:** 2026-04-22
**Status:** Active

## Phase Goal
Resolve proxy leakage and visibility gaps in persistent sessions.

## Validation Strategy

### Dimension 8: Automated Verification
| Req ID | Behavior | Test Type | Automated Command | Status |
|--------|----------|-----------|-------------------|--------|
| SESS-03 | Proxy persisted and reused | integration | `uv run pytest tests/integration/test_proxy_persistence.py` | COVERED |
| NAV-02 | Headful toggle works | smoke | `uv run pytest tests/smoke/test_headful_toggle.py` | COVERED |

## Validation Audit 2026-04-22
| Metric | Count |
|--------|-------|
| Gaps found | 2 |
| Resolved | 2 |
| Escalated | 0 |

## Acceptance Criteria
- [x] SessionManager correctly persists proxy settings to config.json.
- [x] BrowserDriver loads proxy settings from session when no CLI override provided.
- [x] SOCKS5 proxies correctly trigger remote DNS resolution.
- [x] All CLI interaction commands support --headful flag.
