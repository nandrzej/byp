# Research: Phase 5 - Agent Runtime Optimization

## 1. Playwright Deprecations (WR-02)

**Current State**: `BrowserDriver.execute_action` already uses `locator.press_sequentially` for the "type" action.
**Action**: Verify if any other `type()` calls exist in the codebase or dependencies.
**Decision**: No further code changes needed for `press_sequentially` if verified, but should add a test case specifically for the `type` action to ensure it works as expected.

## 2. Snapshot Staleness Check (WR-04)

**Problem**: Agents use `@eN` references from a previous `snapshot`. If the page changes between `snapshot` and `click`, the wrong element might be targeted or the action might fail.

**Proposed Solution**:
1.  **Snap ID**: When `get_snapshot()` is called, generate a unique `snapshot_id` (e.g., hash of the tree or a timestamp).
2.  **Validation**: In `execute_action`, we can't easily "re-snapshot" without losing the performance gain, but we can verify the *target element* still exists and matches the expected role/name before acting.
3.  **Enhanced Validation**: Store a small "fingerprint" of the target element (role + name + nth index) and check if `locator.count() == 1` and it's visible.
4.  **Wait for Stability**: Optionally add a `wait_for_stable_dom` utility that checks if the Accessibility Tree is still changing.

**Decision**: Implement a "Pre-Action Validation" step in `execute_action` that verifies the element's existence and role/name match before proceeding.

## 3. Screenshot Memory Optimization (WR-01)

**Problem**: `get_screenshot` returns the full bytes. For large pages or many sessions, this can be memory-intensive.
**Proposed Solution**:
1.  **Format Selection**: Allow specifying `type="jpeg"` and `quality` to reduce byte size.
2.  **Scale**: Playwright supports `scale="css"` or `scale="device"`. Reducing scale can save memory.
3.  **Streaming**: If saving to a file, use Playwright's `path` argument directly (already implemented but can be refined).
4.  **Capping**: Limit maximum dimensions for agent-bound screenshots.

**Decision**: Add `quality` and `scale` parameters to `get_screenshot`. Default to optimized settings for AI agents.

## 4. Sync/Async Captcha Bridge

**Problem**: `BrowserDriver` is sync, `playwright-captcha` is async.
**Proposed Solution**:
1.  Use `asyncio.run()` in a separate thread or use the `sync_api` of a solver if available.
2.  Since we are using `camoufox.sync_api`, we must be careful with event loops.
3.  Actually, `playwright-captcha` has a `ClickSolver` that might have sync-friendly ways if we use `threading`.
4.  Better: Use `asyncio.new_event_loop().run_until_complete()` inside `_solve_pending_captchas`.

**Decision**: Implement a robust sync wrapper for the async captcha solver.

## 5. Architectural Responsibility Map

| Tier | Component | Responsibility |
|------|-----------|----------------|
| UI/CLI | `byp.cli.main` | Arg parsing, JSON output formatting |
| Engine | `byp.engine.driver` | Playwright orchestration, Action validation, Captcha bridging |
| Engine | `byp.engine.tree` | Tree processing, Ref mapping |
| Session | `byp.session.manager` | Persistence, Metadata (`last_url.txt`, `last_snapshot.json`) |
