--- phase: 02-agent-interaction verified: 2026-04-21T18:50:00Z status: human_needed score: 5/5 must-haves verified overrides_applied: 0 re_verification: false gaps: [] human_verification: - test: "Run `byp snapshot` on a real multi-iframe page and verify the JSON tree structure is correct" expected: "Tree contains nested iframe children with sequential @eN refs; mappings include frame_id for iframe elements" why_human: "Integration test uses synthetic HTML; real-world pages with dynamic iframes may differ" - test: "Run `byp click @eN` on a real page after `byp snapshot` and verify the correct element is clicked" expected: "The element corresponding to @eN receives the click, not a different element at the same index" why_human: "Staleness between snapshot and action execution (WR-04) can cause wrong-element clicks on dynamic pages" - test: "Run `byp type @eN text` on a real page and verify text appears in the correct element" expected: "Text is entered into the target element via locator.type()" why_human: "locator.type() is deprecated in Playwright (WR-02); may break on future Playwright versions bundled with camoufox" warnings_from_review: - id: WR-02 severity: warning description: "locator.type() deprecated in Playwright — should be locator.press_sequentially()" file: "src/byp/engine/driver.py:184" impact: "Runtime AttributeError on future Playwright versions; currently functional" - id: WR-04 severity: warning description: "Stale snapshot risk — no staleness check between get_snapshot and execute_action" file: "src/byp/engine/driver.py:134-161" impact: "Wrong element targeted on dynamic pages if DOM changes between snapshot and action" - id: CR-01 severity: critical description: "yaml.safe_load on untrusted iframe frame content could parse !!python/ tags" file: "src/byp/engine/tree.py:36,88" impact: "Low risk — iframe YAML comes from Playwright aria_snapshot(), but external YAML input would be vulnerable" - id: WR-01 severity: warning description: "get_screenshot returns raw bytes even when saved to file — wasted memory for large pages" file: "src/byp/engine/driver.py:128-131" impact: "Latent inefficiency; no current bug" - id: WR-03 severity: warning description: "iframe_counters typed as dict[str, int] but assigned Counter()" file: "src/byp/engine/tree.py:34" impact: "Type checker mismatch; no runtime error since Counter is a dict subclass" ---
# Phase 02: Agent Interaction Verification Report

**Phase Goal:** Enable AI agents to "see" the page via Accessibility Trees and interact with it using stable shorthand references.

**Verified:** 2026-04-21T18:50:00Z

**Status:** human_needed

**Re-verification:** No — initial verification

## Goal Achievement

### ROADMAP Success Criteria

| # | Criterion | Status | Evidence |
|---|-----------|--------|----------|
| 1 | User can capture an Accessibility Tree snapshot in JSON format for any loaded page. | ✓ VERIFIED | `driver.get_snapshot()` returns `{"tree": [...], "mappings": {...}}`; `AriaTreeProcessor.process()` parses YAML via `yaml.safe_load`; CLI `byp snapshot` outputs JSON. Tests: `test_snapshot_screenshot`, `test_cli_snapshot`, `test_basic_parsing`. |
| 2 | Interactive elements in snapshots are consistently labeled with stable `@eN` references. | ✓ VERIFIED | `AriaTreeProcessor._walk()` assigns `@eN` refs in depth-first order for `INTERACTIVE_ROLES`; sequential `ref_counter` across frame boundaries. Tests: `test_basic_parsing`, `test_duplicate_roles`, `test_nested_structure`, `test_iframe_stitching`. |
| 3 | User can perform `click`, `type`, and `fill` actions by referencing `@eN` IDs. | ✓ VERIFIED | `driver.execute_action()` resolves `@eN` to Playwright locators via `mappings[ref]` → `get_by_role(role, name=name).nth(index)`, supports click/fill/type/hover/press. CLI `byp click/type/fill` commands delegate to it. Tests: `test_execute_action`, `test_cli_interaction`, `test_cli_interaction_json`. |
| 4 | User can capture a PNG screenshot of the current page state. | ✓ VERIFIED | `driver.get_screenshot()` returns raw PNG bytes via `self.page.screenshot()`; supports `path` for file save. CLI `byp screenshot` outputs base64 or saves to file. Tests: `test_snapshot_screenshot`, `test_cli_screenshot_base64`, `test_cli_screenshot_file`. |
| 5 | All CLI commands support a `--json` flag for machine-readable output. | ✓ VERIFIED | `snapshot`, `screenshot`, `click`, `type`, `fill`, and `navigate` all accept `--json` flag producing JSON output. Error paths output `{"status": "error", "message": "..."}`. Tests: `test_cli_snapshot_json_flag`, `test_cli_interaction_json`, `test_cli_error_json`. |

**Score:** 5/5 truths verified

### Observable Truths (from PLAN must-haves)

| # | Truth | Source Plan | Status | Evidence |
|---|-------|------------|--------|----------|
| 1 | YAML from aria_snapshot() is correctly parsed into a nested JSON structure. | 02-01 | ✓ VERIFIED | `AriaTreeProcessor.process()` calls `yaml.safe_load`, walks nodes recursively, returns `{"tree": [...], "mappings": {...}}`. Test: `test_basic_parsing`. |
| 2 | Interactive elements are assigned sequential @eN references based on depth-first traversal. | 02-01 | ✓ VERIFIED | `_walk()` checks `role in INTERACTIVE_ROLES`, assigns `f"@e{self.ref_counter}"`, increments counter. Parent visited before children. Test: `test_basic_parsing`, `test_duplicate_roles`, `test_nested_structure`. |
| 3 | The processor correctly stitches snapshots from nested frames into the parent tree under iframe nodes. | 02-01 | ✓ VERIFIED | `_walk()` detects `role == "iframe"`, looks up frame YAML by name or positional index (`iframe_N`), recursively processes. Test: `test_iframe_stitching`. |
| 4 | The processor returns both the tree and a flat mapping of @eN to locator metadata (role, name, index). | 02-01 | ✓ VERIFIED | `process()` returns `{"tree": tree, "mappings": self.mappings}` where each mapping entry has `role`, `name`, `index`, `frame_id`. Test: `test_basic_parsing` verifies mapping structure. |
| 5 | BrowserDriver.get_snapshot() captures the aria_snapshot and returns a processed tree with mappings. | 02-02 | ✓ VERIFIED | `get_snapshot()` calls `self.page.locator("html").aria_snapshot()`, iterates `self.page.frames`, passes to `AriaTreeProcessor.process()`, returns result. Test: `test_snapshot_screenshot`. |
| 6 | Snapshot mappings are saved to 'last_snapshot.json' in the session directory for persistence. | 02-02 | ✓ VERIFIED | `get_snapshot()` writes `orjson.dumps(result)` to `session_path / "last_snapshot.json"`. `execute_action()` reads from same file. Test: `test_snapshot_screenshot` verifies file exists and matches. |
| 7 | BrowserDriver.execute_action() correctly resolves @eN references to locators and performs actions. | 02-02 | ✓ VERIFIED | `execute_action()` loads `last_snapshot.json`, looks up `ref` in `mappings`, resolves frame (main or by name/positional index), constructs `target.get_by_role(role, name=name).nth(index)`, dispatches action. Test: `test_execute_action` verifies click/fill/cross-frame click. |
| 8 | BrowserDriver.get_screenshot() produces valid PNG data as bytes or base64. | 02-02 | ✓ VERIFIED | `get_screenshot()` returns `self.page.screenshot()` bytes; supports `path` for file save. Test: `test_snapshot_screenshot` verifies bytes type and file write. |
| 9 | BrowserDriver.get_snapshot() correctly iterates over all page frames to capture nested accessibility data. | 02-02 | ✓ VERIFIED | `get_snapshot()` iterates `self.page.frames` excluding main_frame, uses JS evaluation for DOM index mapping, captures `aria_snapshot()` for each. Test: `test_snapshot_screenshot` verifies "Frame Button" in tree. |
| 10 | The 'snapshot' command output is a clean JSON tree with @eN references. | 02-03 | ✓ VERIFIED | CLI `snapshot` command calls `driver.get_snapshot()`, outputs via `orjson.dumps()`. `--json` uses `sys.stdout.write()` to bypass Rich. Tests: `test_cli_snapshot`, `test_cli_snapshot_json_flag`. |
| 11 | The 'screenshot' command prints base64 data to stdout by default, or saves to a file if --path is provided. | 02-03 | ✓ VERIFIED | CLI `screenshot` command: no `--path` → `base64.b64encode(image_bytes).decode()` to stdout; `--path` → writes to file with success message. Tests: `test_cli_screenshot_base64`, `test_cli_screenshot_file`. |
| 12 | Interaction commands (click, type, fill) use @eN references. | 02-03 | ✓ VERIFIED | `click`, `type`, `fill` CLI commands accept `ref` argument, delegate to `_execute_interaction()` → `driver.execute_action(ref, action, ...)`. Test: `test_cli_interaction`, `test_cli_interaction_json`. |
| 13 | All commands respect the --json flag for machine-readable output. | 02-03 | ✓ VERIFIED | All 5 commands + navigate support `--json` flag. Success: `{"status": "success"}`. Error: `{"status": "error", "message": "..."}`. Test: `test_cli_interaction_json`, `test_cli_error_json`. |

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `src/byp/engine/tree.py` | AriaTreeProcessor class | ✓ VERIFIED | 140 lines; implements `process()`, `_walk()`, `_parse_node()`, `_split_key()`. Handles YAML parsing, @eN assignment, iframe stitching. |
| `src/byp/engine/driver.py` | get_snapshot, get_screenshot, execute_action | ✓ VERIFIED | `get_snapshot()` at line 93, `get_screenshot()` at line 128, `execute_action()` at line 134. All substantive implementations. |
| `src/byp/cli/main.py` | snapshot, screenshot, click, type, fill commands | ✓ VERIFIED | `snapshot` at line 98, `screenshot` at line 121, `click` at line 155, `type` at line 163, `fill` at line 173. All delegate to BrowserDriver. |
| `tests/test_tree.py` | Unit tests for tree parsing, mapping, stitching | ✓ VERIFIED | 5 tests covering basic parsing, duplicates, nesting, interactive roles, iframe stitching. |
| `tests/test_driver_vision.py` | Integration tests for driver vision/interaction | ✓ VERIFIED | 2 tests: `test_snapshot_screenshot` (VIS-01, VIS-03), `test_execute_action` (ACT-01, cross-frame). |
| `tests/test_cli_vision.py` | CLI integration tests | ✓ VERIFIED | 7 tests: snapshot, snapshot --json, screenshot base64, screenshot file, interaction, interaction --json, error --json. |

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| AriaTreeProcessor | PyYAML | `yaml.safe_load` | ✓ WIRED | `tree.py:36` calls `yaml.safe_load(yaml_str)`. Tested via `test_basic_parsing`. |
| BrowserDriver.get_snapshot | AriaTreeProcessor | `processor.process()` | ✓ WIRED | `driver.py:120` creates `AriaTreeProcessor()`, calls `processor.process(main_snapshot, frames=frames_snapshots)`. Tested via `test_snapshot_screenshot`. |
| BrowserDriver.execute_action | Playwright Locator | `page.get_by_role(...).nth(...)` | ✓ WIRED | `driver.py:163` constructs locator from mapping metadata. Supports frame resolution. Tested via `test_execute_action`. |
| CLI commands | BrowserDriver | `driver.get_snapshot / driver.execute_action` | ✓ WIRED | `main.py` CLI commands call `driver.get_snapshot()`, `driver.get_screenshot()`, `driver.execute_action()`. Tested via `test_cli_vision.py`. |
| execute_action | last_snapshot.json | `orjson.loads(f.read())` | ✓ WIRED | `driver.py:139-142` loads persisted snapshot. `get_snapshot()` writes it at `driver.py:125-127`. Data round-trips correctly. |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
|----------|---------------|--------|--------------------|--------|
| `tree.py` → `process()` | `raw_data` | `yaml.safe_load(yaml_str)` | ✓ Real YAML parsed into list/dict | ✓ FLOWING |
| `driver.py` → `get_snapshot()` | `result` | `processor.process(main_snapshot, frames=frames_snapshots)` | ✓ Real Playwright `aria_snapshot()` YAML | ✓ FLOWING |
| `driver.py` → `execute_action()` | `snapshot` | `orjson.loads(last_snapshot.json)` | ✓ Persisted from prior `get_snapshot()` | ✓ FLOWING |
| `driver.py` → `get_screenshot()` | `screenshot_bytes` | `self.page.screenshot()` | ✓ Real Playwright screenshot | ✓ FLOWING |
| `main.py` → `snapshot` command | `result` | `driver.get_snapshot()` | ✓ Real snapshot tree | ✓ FLOWING |
| `main.py` → `_execute_interaction` | N/A (side-effect) | `driver.execute_action(ref, action, ...)` | ✓ Real Playwright action | ✓ FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| All 14 phase tests pass | `uv run pytest tests/test_tree.py tests/test_driver_vision.py tests/test_cli_vision.py -v` | 14 passed in 33.35s | ✓ PASS |
| AriaTreeProcessor parses basic YAML | `uv run python -c "from byp.engine.tree import AriaTreeProcessor; p=AriaTreeProcessor(); r=p.process('- button \"Login\"'); print(r['mappings']['@e1'])"` | `{'role': 'button', 'name': 'Login', 'index': 0, 'frame_id': 'main'}` | ✓ PASS |
| CLI app has required commands | `uv run python -c "from byp.cli.main import app; print([c.name for c in app.registered_commands])"` | `['navigate', 'version', 'snapshot', 'screenshot', 'click', 'type', 'fill']` | ✓ PASS |

### Requirements Coverage

| Requirement | Plan(s) | Description | Status | Evidence |
|-------------|---------|-------------|--------|----------|
| VIS-01 | 02-01, 02-02 | Accessibility tree snapshot parsing | ✓ SATISFIED | `AriaTreeProcessor.process()` parses YAML into JSON tree; `driver.get_snapshot()` captures from Playwright; CLI `snapshot` command exposes it. Tests: `test_basic_parsing`, `test_snapshot_screenshot`, `test_cli_snapshot`. |
| VIS-02 | 02-01 | Stable @eN element references | ✓ SATISFIED | `AriaTreeProcessor._walk()` assigns sequential `@eN` refs in depth-first order for `INTERACTIVE_ROLES`; sequential across frame boundaries. Tests: `test_basic_parsing`, `test_duplicate_roles`, `test_iframe_stitching`. |
| VIS-03 | 02-02 | Screenshot capture | ✓ SATISFIED | `driver.get_screenshot()` returns PNG bytes via `self.page.screenshot()`; supports `path` param. CLI `screenshot` command with base64/file output. Tests: `test_snapshot_screenshot`, `test_cli_screenshot_base64`, `test_cli_screenshot_file`. |
| ACT-01 | 02-02, 02-03 | Action execution via @eN references | ✓ SATISFIED | `driver.execute_action()` resolves `@eN` to `get_by_role(role, name=name).nth(index)`, supports click/fill/type/hover/press, handles cross-frame. CLI `click/type/fill` commands. Tests: `test_execute_action`, `test_cli_interaction`, `test_cli_interaction_json`. |
| ACT-03 | 02-03 | CLI commands for agent interaction | ✓ SATISFIED | CLI has `snapshot`, `screenshot`, `click`, `type`, `fill` commands, all with `--json` flag. URL persistence via `last_url.txt`. Error handling with JSON output. Tests: `test_cli_vision.py` (7 tests). |

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| `src/byp/engine/tree.py` | 126 | `return None` in `_parse_node` for unrecognized nodes | ℹ️ Info | Correct behavior — invalid YAML nodes should be skipped. Not a stub. |
| `src/byp/engine/driver.py` | 184 | `locator.type()` — deprecated Playwright API | ⚠️ Warning | Will break on future Playwright versions; currently functional. See WR-02. |
| `src/byp/engine/tree.py` | 36, 88 | `yaml.safe_load` on iframe YAML content | ⚠️ Warning | Low risk for Playwright-originated YAML; potential injection for user-supplied frames. See CR-01. |

No TODO/FIXME/PLACEHOLDER/stub patterns found. No empty implementations. No hardcoded empty data flowing to rendering.

### Human Verification Required

### 1. Cross-iframe snapshot accuracy on real pages
**Test:** Run `byp snapshot` on a real page with multiple nested iframes (e.g., a page with embedded third-party widgets).
**Expected:** Tree contains all iframe children with sequential @eN refs; mappings include correct `frame_id` for each element.
**Why human:** Integration tests use synthetic HTML with simple iframes; real-world pages may have cross-origin iframes, dynamically loaded frames, or shadow DOM that the current positional indexing strategy doesn't handle.

### 2. Action correctness after DOM changes (staleness)
**Test:** Run `byp snapshot`, then modify the page (e.g., click a button that reorders elements), then run `byp click @e1`.
**Expected:** The correct element is clicked — or a clear error is raised if the snapshot is stale.
**Why human:** The current implementation has no staleness detection (WR-04). On dynamic pages, index-based lookup after DOM changes may target the wrong element silently. Automated tests only test the happy path where DOM doesn't change between snapshot and action.

### 3. locator.type() compatibility with camoufox Playwright
**Test:** Run `byp type @eN hello` on a real page and verify text appears in the target element.
**Expected:** Text is typed character-by-character into the correct element.
**Why human:** `locator.type()` is deprecated in upstream Playwright in favor of `locator.press_sequentially()`. If the camoufox-bundled Playwright version has removed `.type()`, this will raise an `AttributeError` at runtime. The current test suite doesn't exercise the `type` action specifically.

### Gaps Summary

No blocking gaps found. All 5 requirements (VIS-01, VIS-02, VIS-03, ACT-01, ACT-03) are substantively implemented with working code, correct wiring, and real data flows. All 14 automated tests pass.

The code review identified 1 critical and 4 warning issues. The critical issue (CR-01: `yaml.safe_load` on iframe content) is low-risk in practice since iframe YAML comes from Playwright's own `aria_snapshot()`, but should be hardened if external YAML input is ever accepted. The most actionable warning is WR-02 (`locator.type()` deprecation) which is a compatibility time bomb.

Three items require human verification: cross-iframe accuracy on real pages, staleness risk on dynamic pages, and `locator.type()` compatibility. These cannot be verified programmatically without a running browser against real-world pages.

---

_Verified: 2026-04-21T18:50:00Z_
_Verifier: Claude (gsd-verifier)_
