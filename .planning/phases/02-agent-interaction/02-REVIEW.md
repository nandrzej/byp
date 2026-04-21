---
phase: "02"
reviewed: 2026-04-21T18:45:00Z
depth: standard
files_reviewed: 7
files_reviewed_list:
  - pyproject.toml
  - src/byp/cli/main.py
  - src/byp/engine/driver.py
  - src/byp/engine/tree.py
  - tests/test_cli_vision.py
  - tests/test_driver_vision.py
  - tests/test_tree.py
findings:
  critical: 1
  warning: 4
  info: 3
  total: 8
status: issues_found
---

# Phase 02: Code Review Report

**Reviewed:** 2026-04-21T18:45:00Z
**Depth:** standard
**Files Reviewed:** 7
**Status:** issues_found

## Summary

Reviewed all 7 Phase 02 files at standard depth. The overall architecture is sound: AriaTreeProcessor cleanly separates YAML parsing from driver concerns, CLI commands delegate properly to BrowserDriver, and tests exercise the main integration paths.

One critical issue found: `yaml.safe_load` is not safe against arbitrary Python object instantiation for certain YAML tag types (e.g., `!!python/object/apply:`). While `safe_load` is the correct PyYAML API, a malicious or corrupted snapshot could still construct Python objects if the YAML contains non-standard tags that PyYAML resolves before raising. The risk is low since snapshots come from Playwright's own `aria_snapshot()`, but any external YAML input (e.g., user-supplied via `frames` parameter) is vulnerable.

Several warnings around error handling gaps, a type annotation bug, and a subtle Playwright API concern with `locator.type()`. Info items cover minor test and style issues.

## Critical Issues

### CR-01: yaml.safe_load on untrusted iframe frame content

**File:** `src/byp/engine/tree.py:36,88`

**Issue:** `yaml.safe_load` is called twice in `process()`: once for the main snapshot (line 36) and once inside `_walk` for each iframe's YAML content (line 88). The main snapshot comes from Playwright's `aria_snapshot()` and is trusted, but the `frames` dict values (iframe snapshots) are also passed through `yaml.safe_load`. While `safe_load` restricts Python-specific tags, it still parses standard YAML tags (`!!python/name:`, `!!python/module:`) which can leak information or cause side effects in certain PyYBUF configurations. More critically, if any caller passes user-controlled YAML as frame content, this becomes a direct injection vector.

**Fix:** Use `yaml.safe_load` with an explicit `Loader=yaml.SafeLoader` kwarg (the current default, but being explicit documents intent), and consider adding a validation pass that rejects any YAML containing `!!python/` tags before parsing. For defense-in-depth, validate that `raw_data` and `frame_data` are lists/dicts of expected shape after parsing.

```python
raw_data = yaml.safe_load(yaml_str, Loader=yaml.SafeLoader)
# ... after parse, validate structure
if raw_data is not None and not isinstance(raw_data, (list, dict)):
    raise ValueError(f"Unexpected YAML structure: {type(raw_data).__name__}")
```

## Warnings

### WR-01: BrowserDriver.get_screenshot returns raw bytes even when saved to file — CLI inconsistent

**File:** `src/byp/engine/driver.py:128-131` and `src/byp/cli/main.py:149-158`

**Issue:** `get_screenshot(path=path)` always returns the full screenshot bytes, even when `path` is provided and the bytes are already written to disk. The CLI `screenshot` command then base64-encodes and prints those same bytes to stdout when no `--path` is given, which is correct. But when `--path` IS given, `image_bytes` is still populated (line 149) and unused — the code correctly prints the path-based message instead. This isn't a bug but is a latent one: if a future caller uses the return value without checking whether it was also written to a file, they get duplicate I/O. More importantly, for large pages this means holding the full image in memory even when the caller only needs it persisted to disk.

**Fix:** Return `None` or an empty bytes when `path` is provided, or restructure so the caller chooses the output mode:

```python
def get_screenshot(self, path: Optional[Path] = None) -> bytes:
    if not self.page:
        raise RuntimeError("Browser not launched. Call launch() first.")
    screenshot_bytes = self.page.screenshot()
    if path:
        path.write_bytes(screenshot_bytes)
    return screenshot_bytes  # Always return bytes — caller decides what to do
```

This is the current behavior, so the fix is documentation — add a docstring note that bytes are always returned regardless of `path`. No code change needed, but callers should be aware.

### WR-02: Locator.type() may not exist in Playwright — should be locator.press_sequentially()

**File:** `src/byp/engine/driver.py:184`

**Issue:** `locator.type()` was deprecated in Playwright and may be removed. The Playwright Python API uses `locator.press_sequentially()` as the replacement. If the camoufox/Playwright version bundled doesn't support `.type()`, this will raise an `AttributeError` at runtime. This is a silent compatibility time bomb — it only fires when the `type` action is actually used.

**Fix:** Use `locator.press_sequentially()` which is the current Playwright API:

```python
elif action == "type":
    locator.press_sequentially(str(action_arg))
```

If backward compatibility with older Playwright is needed, add a feature detection check at launch time.

### WR-03: Type annotation bug — iframe_counters declared as dict[str, int] but assigned Counter

**File:** `src/byp/engine/tree.py:34`

**Issue:** `self.iframe_counters: dict[str, int] = Counter()` — the type annotation says `dict[str, int]` but the actual value is a `Counter`, which is a `dict subclass`. While this doesn't cause a runtime error (Counter is a dict subclass), the annotation is semantically wrong. `Counter` supports integer addition via `+=`, default-zero access, and `most_common()` — none of which are in the `dict[str, int]` contract. Any type checker (mypy, pyright) will flag mismatches when callers use Counter-specific methods.

**Fix:**

```python
self.iframe_counters: dict[str, int] = Counter()
# Change annotation to match the actual type:
self.iframe_counters: Counter = Counter()
```

Or if Counter behavior isn't needed, use a plain dict:

```python
self.iframe_counters: dict[str, int] = {}
# And change the usage at line 77 from:
self.iframe_counters[frame_id] += 1
# to:
self.iframe_counters[frame_id] = self.iframe_counters.get(frame_id, 0) + 1
```

### WR-04: Stale snapshot on DOM changes between get_snapshot and execute_action

**File:** `src/byp/engine/driver.py:134-161`

**Issue:** `execute_action` loads the persisted `last_snapshot.json` and uses `.nth(index)` to locate elements. If the DOM changed between `get_snapshot()` and `execute_action()` (e.g., dynamic content, AJAX updates), the index-based lookup will target the wrong element silently. There's no staleness check — the action will execute on whatever element currently matches the role+name at that index, which may be a completely different element than the one the user intended.

**Fix:** This is a known limitation of the aria-snapshot approach. Mitigate by: (1) adding a timestamp to the snapshot metadata, (2) warning if the snapshot is older than N seconds, or (3) re-snapshotting before action execution and validating the mappings haven't shifted. At minimum, document this limitation:

```python
# In execute_action docstring:
# NOTE: Actions use the last captured snapshot for element resolution.
# If the DOM has changed since get_snapshot(), the wrong element may be targeted.
# Call get_snapshot() again if the page may have changed.
```

## Info

### IN-01: CLI `type` command shadows Python builtin

**File:** `src/byp/cli/main.py:181`

**Issue:** The command function `def type(...)` shadows the Python builtin `type()`. While this works because Typer registers it as a CLI command, any code in this module that needs `type()` as a builtin must now use `builtins.type()`. This is a minor maintainability concern.

**Fix:** Rename the command to `type_text` or keep the current name but be aware of the shadowing. This is a convention choice, not a bug.

### IN-02: Test fixture doesn't verify browser closure on failure

**File:** `tests/test_driver_vision.py:11-18`

**Issue:** The `driver` fixture uses `yield driver` / `driver.close()` cleanup, but if `driver.launch()` or the test itself raises, `driver.close()` may not be called (e.g., if launch fails before the yield). The fixture should use try/finally or rely on the driver's `__enter__`/`__exit__` context manager pattern for guaranteed cleanup.

**Fix:**

```python
@pytest.fixture
def driver(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    driver = BrowserDriver(session_name="test-vision")
    driver.launch(headless=True)
    try:
        yield driver
    finally:
        driver.close()
```

### IN-03: write_text without explicit encoding

**File:** `src/byp/cli/main.py:53`

**Issue:** `meta_file.write_text(url)` doesn't specify encoding. On Windows, this uses the system default encoding (e.g., cp1252), which could fail for URLs with non-ASCII characters. Since `requires-python = ">=3.13"` and this runs on macOS/Linux by default (where UTF-8 is the filesystem encoding), the practical risk is near-zero, but explicit is better than implicit.

**Fix:**

```python
meta_file.write_text(url, encoding="utf-8")
```

Similarly for the read at line 46:

```python
return meta_file.read_text(encoding="utf-8").strip() or None
```

---

_Reviewed: 2026-04-21T18:45:00Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
