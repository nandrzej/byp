# Phase 03: Stealth & Persistence Hardening - Validation

**Created:** 2026-04-22
**Status:** Active

## Phase Goal
Resolve proxy leakage and visibility gaps in persistent sessions.

## Validation Strategy

### Dimension 8: Automated Verification
| Req ID | Behavior | Test Type | Automated Command |
|--------|----------|-----------|-------------------|
| SESS-03 | Proxy persisted and reused | integration | `pytest tests/integration/test_proxy_persistence.py` |
| NAV-02 | Headful toggle works | smoke | `pytest tests/smoke/test_headful_toggle.py` |

## Acceptance Criteria
- [ ] SessionManager correctly persists proxy settings to config.json.
- [ ] BrowserDriver loads proxy settings from session when no CLI override provided.
- [ ] SOCKS5 proxies correctly trigger remote DNS resolution.
- [ ] All CLI interaction commands support --headful flag.
