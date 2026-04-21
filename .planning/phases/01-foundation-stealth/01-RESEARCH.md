# Phase 1: Foundation & Stealth - Research

**Researched:** 2026-04-21
**Domain:** Browser Automation, Anti-detection, Session Persistence
**Confidence:** HIGH

## Summary

This research establishes the technical foundation for `byp` using the Camoufox engine. Camoufox is a hardened Firefox fork that implements stealth at the C++ level, avoiding common pitfalls of JavaScript-based injection. Session persistence will be handled via Playwright's persistent context mechanism, mapped to platform-standard XDG directories using `platformdirs`. Stealth requirements, including TLS (JA3) consistency and User-Agent patching, are natively supported by the Camoufox-Playwright integration.

**Primary recommendation:** Use `camoufox.sync_api` for the core runtime, leveraging `NewBrowser(persistent_context=True)` to achieve SESS-01 and SESS-02 while ensuring all fingerprinting remains consistent with the chosen TLS profile.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Stealth Rendering | Browser (Camoufox) | — | Patches are compiled into the binary; no JS detection surface. |
| Session Persistence | OS (XDG Dirs) | API (Playwright) | Uses `platformdirs` to find standard paths for cookies/state. |
| Proxy Integration | API (Camoufox) | Network (Proxy) | Camoufox aligns GeoIP, Timezone, and Locale to the proxy exit IP. |
| UA Consistency | API (Camoufox) | Browser (Patches) | Patching logic ensures `navigator.userAgent` matches the TLS stack. |

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| camoufox | 0.2.x | Stealth Engine | Provides C++ level patches for browser fingerprints. |
| playwright | 1.58.x | Automation Driver | Underlying protocol for browser interaction. |
| platformdirs | 4.3.x | XDG Support | Cross-platform standard for data/cache locations. |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| browserforge | Latest | Fingerprint Gen | Integrated into Camoufox for realistic profile generation. |
| pytest | 9.0.x | Validation | Standard Python testing framework for functional verification. |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Camoufox | Puppeteer Stealth | Puppeteer Stealth uses JS overrides which are trivial to detect via `toString()` or property descriptors. |
| Playwright | Selenium | Selenium lacks the modern frame/request interception capabilities needed for high-performance automation. |

**Installation:**
```bash
uv add camoufox playwright platformdirs
uv run python -m camoufox fetch
```

## Architecture Patterns

### System Architecture Diagram
```mermaid
graph TD
    User[User/CLI] -->|Session Name| Orchestrator[byp Orchestrator]
    Orchestrator -->|XDG Lookup| PlatformDirs[platformdirs]
    PlatformDirs -->|Path| Storage[(XDG Data Dir)]
    Orchestrator -->|Launch| Camoufox[Camoufox Engine]
    Camoufox -->|Load Profile| Storage
    Camoufox -->|Proxy Tunnel| Proxy[Proxy Server]
    Proxy -->|Exit IP| Target[Target Website]
    Target -->|Consistency Check| Camoufox
```

### Recommended Project Structure
```
src/byp/
├── session/
│   ├── manager.py      # SESS-01: Session lifecycle and XDG mapping
│   └── proxy.py        # SESS-03: Proxy configuration and GeoIP alignment
├── engine/
│   ├── driver.py       # NAV-01/02: Camoufox initialization and headless toggle
│   └── patcher.py      # NAV-03: UA and TLS consistency checks
└── cli/
    └── main.py         # Command-line entry point
```

### Pattern 1: Persistent Context with XDG
**What:** Mapping Playwright's `user_data_dir` to XDG paths.
**When to use:** On every session creation to ensure data survives between restarts.
**Example:**
```python
# Source: [VERIFIED: platformdirs + camoufox docs]
from platformdirs import PlatformDirs
from camoufox.sync_api import Camoufox

dirs = PlatformDirs("byp", "byp-project")
session_path = dirs.user_data_path / "sessions" / "my-session"

with Camoufox(
    persistent_context=True,
    user_data_dir=str(session_path),
    headless=True
) as browser:
    page = browser.new_page()
    page.goto("https://example.com")
```

### Anti-Patterns to Avoid
- **Manual Cookie Injection:** Do not manually set cookies via JSON if persistence is active; let the browser handle the sqlite/cookie store to avoid missing session storage or IndexedDB state.
- **Mismatched Proxy/TZ:** Never set a proxy without enabling `geoip=True`, as mismatched Geolocation/Timezone/IP is a primary trigger for Cloudflare/Datadome.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Fingerprint Randomization | Custom generator | `browserforge` | Realistic distributions of screen sizes, OS versions, and hardware. |
| JS Injection Sanitization | Custom overrides | Camoufox Patches | Camoufox uses C++ patches to hide automation markers (e.g., `navigator.webdriver`). |
| XDG Logic | Hardcoded paths | `platformdirs` | Respects user environment (Linux/Mac/Windows) and permissions. |

## Common Pitfalls

### Pitfall 1: Headless Detection via TLS
**What goes wrong:** Servers detect "Headless" because the TLS stack (JA3) doesn't match the reported User-Agent.
**How to avoid:** Use Camoufox's built-in UA consistency which forces the engine to use a TLS profile matching the UA's browser version.

### Pitfall 2: XDG Path Collisions
**What goes wrong:** Multiple sessions overwriting the same directory.
**How to avoid:** Always use unique subdirectories under `user_data_path/sessions/{name}`.

## Code Examples

### SESS-03: Proxy Integration with GeoIP
```python
# Source: [CITED: camoufox.com/docs]
from camoufox.sync_api import Camoufox

with Camoufox(
    proxy={"server": "http://proxy.example.com:8080"},
    geoip=True  # Automatically spoofs timezone, locale, and geo to match proxy
) as browser:
    page = browser.new_page()
    page.goto("https://ipinfo.io/json")
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `puppeteer-stealth` | C++ Browser Patches | 2024 (Camoufox) | Dramatic reduction in detection by high-end anti-bots (Datadome, Cloudflare Turnstile). |
| Manual `.env` paths | `platformdirs` | Standard | Cleaner Linux/Mac integration, portable across user accounts. |

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Playwright 1.58+ supports Python 3.14 | Standard Stack | [LOW] If 3.14 is too new, might need to downgrade to 3.13 for stability. |
| A2 | Camoufox `persistent_context` works with all features | Pattern 1 | [MEDIUM] Some stealth features might behave differently in persistent mode vs ephemeral. |

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python | Runtime | ✓ | 3.14.4 | — |
| uv | Package Management | ✓ | 0.11.7 | pip |
| Playwright | Browser Driver | ✓ | 1.58.0 | — |
| Xvfb | Virtual Display | ✗ | — | Headless mode (standard) |

**Missing dependencies with no fallback:**
- None.

**Missing dependencies with fallback:**
- `Xvfb`: Only needed for `headless="virtual"`. Standard `headless=True` is the primary path.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest |
| Config file | `pytest.ini` |
| Quick run command | `pytest -m "not slow"` |
| Full suite command | `pytest` |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| SESS-01 | Named session persistence | Integration | `pytest tests/test_sessions.py::test_named_session` | ❌ Wave 0 |
| SESS-02 | XDG directory usage | Integration | `pytest tests/test_sessions.py::test_xdg_paths` | ❌ Wave 0 |
| SESS-03 | Proxy-IP GeoIP alignment | Smoke | `pytest tests/test_proxy.py::test_proxy_alignment` | ❌ Wave 0 |
| NAV-01 | Camoufox navigation | Smoke | `pytest tests/test_navigation.py::test_camoufox_active` | ❌ Wave 0 |
| NAV-03 | UA Consistency check | Smoke | `pytest tests/test_navigation.py::test_ua_consistency` | ❌ Wave 0 |

### Wave 0 Gaps
- [ ] `tests/conftest.py` — Camoufox browser fixtures.
- [ ] `tests/test_sessions.py` — Session persistence checks.
- [ ] `tests/test_navigation.py` — Stealth verification checks.

## Security Domain

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V5 Input Validation | yes | Validate URL formats and session names (alphanumeric). |
| V6 Cryptography | yes | Proxy credentials handled via Playwright's secure injection. |

### Known Threat Patterns for Camoufox

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Fingerprint Collision | Information Disclosure | Rotate seeds on every new session launch unless persistence is requested. |
| Session Hijacking | Information Disclosure | Protect XDG directories with standard OS permissions (0700). |

## Sources

### Primary (HIGH confidence)
- `/cloverlabsai/camoufox` - Camoufox documentation and examples.
- `/tox-dev/platformdirs` - XDG directory management.
- `https://camoufox.com/stealth/` - Stealth internals documentation.

### Metadata
**Confidence breakdown:**
- Standard stack: HIGH - Verified versions and environment compatibility.
- Architecture: HIGH - Standard Playwright patterns used.
- Pitfalls: MEDIUM - Relying on Camoufox to handle complex TLS/UA alignment.

**Research date:** 2026-04-21
**Valid until:** 2026-05-21
