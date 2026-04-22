# Phase 03: Stealth & Persistence Hardening - Research

**Researched:** 2026-04-22
**Domain:** Browser Stealth & Session Persistence
**Confidence:** HIGH

## Summary

This phase resolves critical proxy leakage and visibility gaps identified in the v1.0 audit. The primary issue is that while Phase 1 established session persistence for cookies and local storage, it failed to persist session-level configuration (proxies), leading to IP leakage in subsequent CLI commands (`click`, `snapshot`, etc.). 

**Primary recommendation:** Extend `SessionManager` to handle a `config.json` for persistent session settings, and update `BrowserDriver` to treat the session as the primary source of truth for both state and configuration, ensuring that all sub-commands inherit proxy and headless settings correctly.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Proxy Persistence | Database / Storage | — | `SessionManager` persists settings to `config.json` in XDG directories. |
| Stealth Configuration | API / Backend | Browser / Client | `BrowserDriver` orchestrates Camoufox/Playwright with geo-spoofing. |
| Visibility Toggle | Browser / Client | — | CLI flags control headless/headful mode in the browser engine. |

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| camoufox | 0.2.x | Stealth browser engine | Patches Firefox to pass advanced bot detection. |
| playwright | 1.4x.x | Browser automation | Robust, cross-platform automation framework. |
| typer | 0.12.x | CLI interface | Standard for Python CLI tools with type safety. |
| orjson | 3.10.x | JSON processing | High-performance JSON serialization for snapshots/config. |
| platformdirs | 4.2.x | XDG standard paths | Ensures cross-platform persistence in standard locations. |

**Installation:**
```bash
# No new packages required for this phase
pip install camoufox playwright typer orjson platformdirs
```

## Architecture Patterns

### System Architecture Diagram
```mermaid
graph TD
    CLI[Typer CLI] -->|Loads Session| SM[SessionManager]
    CLI -->|Overrides| BD[BrowserDriver]
    SM -->|Reads config.json| BD
    BD -->|Launches| CFX[Camoufox Engine]
    CFX -->|HTTP/SOCKS5| Proxy[Proxy Server]
    Proxy -->|Target| Web[Target Website]
    
    subgraph XDG Session Directory
        SM --- State[Cookies/LocalStorage]
        SM --- Config[config.json: proxy, headless]
    end
```

### Recommended Project Structure
```
src/byp/
├── session/
│   ├── manager.py     # Add config.json handling
│   └── proxy.py       # (Existing) Proxy parsing
└── engine/
    └── driver.py       # Update to load session config
```

### Pattern 1: Session-Level Config Persistence
`SessionManager` should own the lifecycle of `config.json`.
**When to use:** Storing non-volatile session settings like proxy URLs and default headless preferences.

### Pattern 2: Multi-Command Configuration Inheritance
Commands should default to session settings but allow CLI overrides.
1. Command starts.
2. `BrowserDriver` initialized with `session_name`.
3. `BrowserDriver` loads proxy from `SessionManager` if none provided via CLI.
4. `BrowserDriver` launches with correct settings.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Geo-spoofing | Custom IP/Location logic | `Camoufox(geoip=True)` | Camoufox handles Timezone, Locale, and Geolocation alignment automatically. |
| SOCKS5 Proxy | Custom socket handling | Playwright native proxy | Playwright's Firefox engine has robust, native SOCKS5/HTTP proxy support. |
| DNS Leakage | Custom DNS resolution | `network.proxy.socks_remote_dns` | Standard Firefox preference ensures DNS resolution happens on the proxy. |

## Common Pitfalls

### Pitfall 1: DNS Leakage on SOCKS5
**What goes wrong:** Even with a SOCKS5 proxy, the browser may resolve DNS queries locally, revealing the host's location and ISP.
**How to avoid:** For SOCKS5 proxies, explicitly set the Firefox preference `network.proxy.socks_remote_dns` to `True`.

### Pitfall 2: Geo-Inconsistency
**What goes wrong:** Using a proxy in Germany while the browser fingerprint (Timezone/Locale) says "USA".
**How to avoid:** Always use `geoip=True` in Camoufox when a proxy is active to ensure metadata alignment.

### Pitfall 3: Proxy Auth in CLI
**What goes wrong:** Passing credentials in cleartext CLI arguments (`--proxy http://user:pass@host`).
**How to avoid:** While accepted for ease of use, persisting them in `config.json` inside the 0700-protected session directory is more secure than re-entering them.

## Code Examples

### 1. Persisting Proxy in SessionManager
```python
# src/byp/session/manager.py
import orjson

class SessionManager:
    # ... existing ...
    def set_config(self, key: str, value: Any):
        config_path = self.get_path() / "config.json"
        config = self.get_all_config()
        config[key] = value
        config_path.write_bytes(orjson.dumps(config))

    def get_config(self, key: str) -> Optional[Any]:
        return self.get_all_config().get(key)

    def get_all_config(self) -> dict:
        config_path = self.get_path() / "config.json"
        if not config_path.exists():
            return {}
        return orjson.loads(config_path.read_bytes())
```

### 2. DNS Leak Prevention in Driver
```python
# src/byp/engine/driver.py
def launch(self, headless: bool = True):
    # ...
    firefox_user_prefs = {}
    if self.proxy_config and self.proxy_config["server"].startswith("socks"):
        # Force remote DNS for SOCKS proxies to prevent leaks
        firefox_user_prefs["network.proxy.socks_remote_dns"] = True

    self.browser = Camoufox(
        # ...
        firefox_user_prefs=firefox_user_prefs,
        geoip=True if self.proxy_config else False,
    )
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Manual proxy flags | Session-persisted proxy | Phase 3 | Eliminates IP leakage on sub-commands. |
| Hardcoded headless | CLI-toggled headful | Phase 3 | Allows manual inspection and satisfies NAV-02. |
| `locator.type` | `locator.press_sequentially` | Playwright 1.40 | Addresses deprecation warnings (Tech Debt). |

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Playwright Firefox supports `socks5` remote DNS natively via prefs | Don't Hand-Roll | Low - Firefox is well-known for this support. |
| A2 | `Camoufox(geoip=True)` works reliably with all proxy types | Don't Hand-Roll | Medium - Some niche proxies might block the geo-lookup requests. |

## Open Questions (RESOLVED)

1. **Should we support `socks5h://` protocol string?**
   - Recommendation: `parse_proxy_url` should treat `socks5h` as `socks5` but trigger the `socks_remote_dns` preference automatically.

2. **Should `headful` mode be persisted?**
   - Recommendation: No, `headful` is typically a temporary debugging choice. Default to `headless=True` unless explicitly flagged.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| camoufox | Stealth engine | ✓ | 0.2.x | — |
| playwright | Automation | ✓ | 1.4x.x | — |
| Xvfb | Headless headful (Linux) | ✓ | — | Regular headless |

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest |
| Quick run command | `pytest tests/test_session.py -x` |
| Full suite command | `pytest` |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command |
|--------|----------|-----------|-------------------|
| SESS-03 | Proxy persisted and reused | integration | `pytest tests/integration/test_proxy_persistence.py` |
| NAV-02 | Headful toggle works | smoke | `pytest tests/smoke/test_headful_toggle.py` |

## Security Domain

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V5 Input Validation | yes | Validate Proxy URLs using `urllib.parse`. |
| V6 Cryptography | no | (N/A, rely on OS-level directory permissions). |
| V8 Data Protection | yes | Enforce 0700 permissions on session directories. |

### Known Threat Patterns for Stealth

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| IP Leakage | Information Disclosure | Persist proxy across all session sub-commands. |
| DNS Leakage | Information Disclosure | Force remote DNS for SOCKS5 proxies. |
| Metadata Mismatch | Spoofing | Use `geoip=True` to align fingerprints with proxy location. |

## Sources

### Primary (HIGH confidence)
- `camoufox/utils.py` - Verified `launch_options` and `geoip` support.
- `camoufox/sync_api.py` - Verified `persistent_context` usage.
- `byp/.planning/v1.0-MILESTONE-AUDIT.md` - Confirmed gaps.

### Secondary (MEDIUM confidence)
- Playwright Documentation - Proxy settings and SOCKS5 support.
- Mozilla Bugzilla - `socks_remote_dns` behavior in Firefox.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - Core libraries already in use.
- Architecture: HIGH - Clear path to extend existing `SessionManager`.
- Pitfalls: HIGH - DNS leakage is a well-documented issue in stealth automation.

**Research date:** 2026-04-22
**Valid until:** 2026-05-22
