---
phase: 03-stealth-persistence-hardening
reviewed: 2026-04-22T13:10:00Z
depth: standard
files_reviewed: 4
files_reviewed_list:
  - src/byp/session/manager.py
  - src/byp/session/proxy.py
  - src/byp/engine/driver.py
  - src/byp/cli/main.py
findings:
  critical: 1
  warning: 3
  info: 2
  total: 6
status: issues_found
---

# Phase 03: Code Review Report

**Reviewed:** 2026-04-22
**Depth:** standard
**Files Reviewed:** 4
**Status:** issues_found

## Summary

The implementation successfully achieves XDG-compliant session persistence and introduces hardened stealth features like DNS leak protection for proxies. The use of `orjson` and `PlatformDirs` is appropriate. However, there is a critical logic flaw in the CLI's handling of stateful navigation which prevents effective multi-step automation, and a potential race condition in configuration management.

## Critical Issues

### CR-01: Stale URL in Multi-step CLI Operations

**File:** `src/byp/cli/main.py:301-315` (and interaction commands)
**Issue:** The CLI relies on `last_url.txt` to re-navigate the browser before performing actions like `click`, `snapshot`, or `screenshot`. However, only the `navigate` command updates this file. If an interaction (e.g., `click`) causes the browser to navigate to a new page, `last_url.txt` remains stale. Subsequent CLI calls will re-navigate to the old URL, breaking the stateful flow.
**Fix:**
Update `last_url.txt` (or session config) after every action in the CLI if `driver.page.url` has changed.
```python
# In _execute_interaction and other commands:
driver.execute_action(ref, action, ...)
if driver.page:
    _save_last_url(session, driver.page.url)
```

## Warnings

### WR-01: Race Condition in Configuration Persistence

**File:** `src/byp/session/manager.py:53-59`
**Issue:** `set_config` performs a non-atomic Read-Modify-Write operation. If two processes (e.g., two CLI instances or a background worker) update the session config simultaneously, one update will be lost (Last-Write-Wins).
**Fix:** Use a file lock (e.g., `fcntl` or `filelock` library) during the read-modify-write cycle, or implement a more robust storage backend if high concurrency is expected.

### WR-02: Silent Failure in Config Loading

**File:** `src/byp/session/manager.py:43-45`
**Issue:** `get_all_config` catches all exceptions (`Exception`) and silently returns an empty dictionary. This hides configuration corruption or permission issues, making them extremely difficult to debug.
**Fix:** Catch specific exceptions (e.g., `orjson.JSONDecodeError`) and log a warning or re-raise if the file exists but is unreadable.
```python
try:
    return orjson.loads(config_file.read_bytes())
except orjson.JSONDecodeError:
    logger.error(f"Corrupted config file at {config_file}")
    return {}
```

### WR-03: Positional Argument Risk in Action Execution

**File:** `src/byp/engine/driver.py:168`
**Issue:** `execute_action` accepts `*args` and accesses `args[0]` blindly after a length check. While safe from crashes, it's brittle and lacks type safety for complex actions.
**Fix:** Use named parameters for specific actions or a more structured `action_data` dictionary.

## Info

### IN-01: Inconsistent Metadata Storage

**File:** `src/byp/cli/main.py:42-59`
**Issue:** The CLI uses a separate `last_url.txt` file for tracking state, while `SessionManager` already provides a structured `config.json`. This bypasses the session abstraction and creates file bloat.
**Fix:** Store `last_url` inside the session configuration via `SessionManager.set_config("last_url", url)`.

### IN-02: Plaintext Proxy Credentials

**File:** `src/byp/session/manager.py:59`
**Issue:** Proxy URLs, which may contain sensitive credentials (`user:pass`), are stored in plaintext in `config.json`.
**Fix:** While the directory is protected by `0o700` permissions, consider a warning in documentation or using a system keyring for credentials in the future.

---

_Reviewed: 2026-04-22_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
