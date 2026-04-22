# Phase 03: Stealth & Persistence Hardening - Pattern Map

**Mapped:** 2026-04-22
**Files analyzed:** 4 new/modified files
**Analogs found:** 4 / 4

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|-------------------|------|-----------|----------------|---------------|
| `src/byp/session/manager.py` | model | file-I/O | `src/byp/engine/driver.py` (orjson usage) | role-match |
| `src/byp/engine/driver.py` | service | request-response | (Itself) | exact |
| `src/byp/cli/main.py` | controller | request-response | (Itself) | exact |
| `src/byp/session/proxy.py` | utility | transform | (Itself) | exact |

## Pattern Assignments

### `src/byp/session/manager.py` (model, file-I/O)

**Analog:** `src/byp/engine/driver.py` (lines 146-150 for orjson saving)

**Imports pattern**:
```python
import orjson
from typing import Any, Optional
# ... existing imports ...
```

**JSON Persistence pattern** (derived from research and driver.py snapshot logic):
```python
# Save pattern (analogous to driver.py:149)
with open(config_file, "wb") as f:
    f.write(orjson.dumps(config_data, option=orjson.OPT_INDENT_2))

# Load pattern (analogous to driver.py:115)
if config_file.exists():
    with open(config_file, "rb") as f:
        config = orjson.loads(f.read())
```

---

### `src/byp/engine/driver.py` (service, request-response)

**Analog:** `src/byp/engine/driver.py` (current implementation)

**Proxy Integration pattern** (lines 33-35):
```python
# Update __init__ to load from session if proxy_url is None
self.session_manager = SessionManager(session_name)
if proxy_url:
    self.proxy_config = parse_proxy_url(proxy_url)
    self.session_manager.set_config("proxy_url", proxy_url)
else:
    persisted_proxy = self.session_manager.get_config("proxy_url")
    self.proxy_config = parse_proxy_url(persisted_proxy) if persisted_proxy else None
```

**Stealth Hardening pattern** (lines 43-52):
```python
# Update launch() with firefox_user_prefs and geoip
firefox_user_prefs = {}
if self.proxy_config and self.proxy_config["server"].startswith("socks"):
    firefox_user_prefs["network.proxy.socks_remote_dns"] = True

self.browser = Camoufox(
    persistent_context=True,
    user_data_dir=str(session_path),
    headless=headless,
    proxy=self.proxy_config,
    geoip=True if self.proxy_config else False,
    firefox_user_prefs=firefox_user_prefs,
)
```

---

### `src/byp/cli/main.py` (controller, request-response)

**Analog:** `src/byp/cli/main.py` (current implementation)

**Command Inheritance pattern** (lines 80-82):
```python
# All commands should allow --proxy override but default to None 
# so driver.py can load from session
@app.command()
def snapshot(
    session: str = typer.Option("default", "--session", "-s"),
    proxy: Optional[str] = typer.Option(None, "--proxy", "-p"),
    # ...
):
    driver = BrowserDriver(session_name=session, proxy_url=proxy)
```

---

### `src/byp/session/proxy.py` (utility, transform)

**Analog:** `src/byp/session/proxy.py` (current implementation)

**Protocol Normalization pattern** (lines 14-16):
```python
# Handle socks5h normalization
scheme = parsed.scheme
if scheme == "socks5h":
    scheme = "socks5"
server = f"{scheme}://{parsed.hostname}{port_str}"
```

## Shared Patterns

### Fast JSON Processing
**Source:** `src/byp/engine/driver.py`
**Apply to:** `SessionManager` and `BrowserDriver`
```python
import orjson
# Use orjson.dumps(...).decode() for strings
# Use orjson.loads(f.read()) for bytes
```

### CLI Options
**Source:** `src/byp/cli/main.py`
**Apply to:** All new CLI commands
```python
headless: bool = typer.Option(True, "--headless/--headful", help="Run browser in headless mode")
proxy: Optional[str] = typer.Option(None, "--proxy", "-p", help="Proxy URL override")
```

## No Analog Found

Files with no close match in the codebase:

| File | Role | Data Flow | Reason |
|------|------|-----------|--------|
| `tests/integration/test_proxy_persistence.py` | test | event-driven | New integration test suite for cross-command state |

## Metadata

**Analog search scope:** `src/byp/`
**Files scanned:** 6
**Pattern extraction date:** 2026-04-22
