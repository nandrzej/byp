# Phase 1: Foundation & Stealth - Pattern Map

**Mapped:** 2026-04-21
**Files analyzed:** 8 (Identified for creation)
**Analogs found:** 0 / 8 (New project; patterns derived from RESEARCH.md)

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|-------------------|------|-----------|----------------|---------------|
| `src/byp/session/manager.py` | service | file-I/O | RESEARCH.md Pattern 1 | exact |
| `src/byp/session/proxy.py` | utility | request-response | RESEARCH.md SESS-03 | exact |
| `src/byp/engine/driver.py` | service | request-response | RESEARCH.md Pattern 1 | exact |
| `src/byp/engine/patcher.py` | utility | transform | RESEARCH.md NAV-03 | role-match |
| `src/byp/cli/main.py` | controller | request-response | RESEARCH.md CLI | role-match |
| `tests/conftest.py` | config | batch | RESEARCH.md Wave 0 Gaps | exact |
| `tests/test_sessions.py` | test | batch | RESEARCH.md Test Map | exact |
| `tests/test_navigation.py` | test | batch | RESEARCH.md Test Map | exact |

## Pattern Assignments

### `src/byp/session/manager.py` (service, file-I/O)

**Analog:** RESEARCH.md (Pattern 1: Persistent Context with XDG)

**Imports pattern:**
```python
from pathlib import Path
from platformdirs import PlatformDirs
```

**Core XDG pattern:**
```python
dirs = PlatformDirs("byp", "byp-project")
session_base_path = dirs.user_data_path / "sessions"
# Ensure directory exists with 0700 permissions
session_base_path.mkdir(parents=True, exist_ok=True, mode=0o700)
```

**Error handling pattern:**
```python
try:
    # Path validation/creation logic
except PermissionError as e:
    # Standardized logging/re-raise
```

---

### `src/byp/engine/driver.py` (service, request-response)

**Analog:** RESEARCH.md (Pattern 1)

**Imports pattern:**
```python
from camoufox.sync_api import Camoufox
from playwright.sync_api import BrowserContext, Page
```

**Core Camoufox pattern:**
```python
with Camoufox(
    persistent_context=True,
    user_data_dir=str(session_path),
    headless=True,
    geoip=True
) as browser:
    page = browser.new_page()
```

---

### `src/byp/session/proxy.py` (utility, request-response)

**Analog:** RESEARCH.md (SESS-03: Proxy Integration)

**Core Proxy pattern:**
```python
proxy_config = {
    "server": f"{scheme}://{host}:{port}",
    "username": username,
    "password": password,
}
# To be passed directly to Camoufox(proxy=proxy_config)
```

---

## Shared Patterns

### Error Handling & Logging
**Source:** Project Convention
**Apply to:** All core services
- Use `logger = logging.getLogger(__name__)`
- Raise specific exceptions from a (to be created) `src/byp/utils/errors.py` if logic fails.

### Type Hinting
**Source:** `pyproject.toml` (mypy enabled)
**Apply to:** All files
- Use PEP 484 type hints for all function signatures.
- Prefer `list[str]` over `List[str]` (Python 3.14+ target).

### Testing (pytest)
**Source:** `pyproject.toml`
**Apply to:** `tests/`
- Use `pytest.fixture` for browser and session lifecycle.
- Integration tests should use `tmp_path` fixture to avoid polluting real XDG dirs.

## No Analog Found

Files with no close match in the codebase (using structural definitions instead):

| File | Role | Data Flow | Reason |
|------|------|-----------|--------|
| `src/byp/cli/main.py` | controller | request-response | No existing CLI implementation. Will follow standard `argparse` or `click` pattern. |

## Metadata

**Analog search scope:** `./src`, `./tests`, `RESEARCH.md`
**Files scanned:** 0 (codebase is empty)
**Pattern extraction date:** 2026-04-21
