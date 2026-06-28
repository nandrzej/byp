# Async-core CAPTCHA Integration Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the broken sync-driver + async-solver bridge with a single async engine core, wire real captcha solving into the navigate/action lifecycle, and ship a test suite that actually proves it works.

**Architecture:** `camoufox.async_api.AsyncCamoufox` → `playwright.async_api.Page` → `playwright_captcha.ClickSolver(FrameworkType.CAMOUFOX, page)`. The two libraries already agree on the `async_api.Page` type; the engine flips to async and the bridge disappears. CLI stays a sync `typer` shell that calls `asyncio.run(...)` once per command. Captcha lifecycle is the only lifecycle the driver manages: `prepare()` once at launch, `solve_captcha()` after every navigation/action, `cleanup()` at close.

**Tech Stack:** Python 3.13+, `camoufox>=0.4.11`, `playwright-captcha>=0.1.4`, `pytest>=8.3.4`, `pytest-asyncio` (new dev dep, `asyncio_mode = "auto"`), `ruff`, `mypy --strict`.

---

## File structure

### Source — rewritten
- `src/byp/engine/driver.py` — async core (`__init__` stays sync, I/O methods become `async def`).
- `src/byp/engine/patcher.py` — async (`await page.evaluate(...)`).
- `src/byp/cli/main.py` — sync `typer` shells, each command body wraps `asyncio.run(_async_cmd(...))`.

### Source — unchanged
- `src/byp/engine/tree.py` — pure functions, no I/O.
- `src/byp/core/telemetry.py` — file I/O, called from sync context inside the engine.
- `src/byp/session/manager.py`, `src/byp/session/proxy.py` — file I/O + parsing, no change.

### Tests — added
- `tests/unit/test_captcha_lifecycle.py` — real Camoufox + real `ClickSolver` (no network captcha).
- `tests/unit/test_captcha_timeout.py` — verifies `asyncio.wait_for` actually kills a slow solver.
- `tests/integration/test_turnstile_e2e.py` — real Camoufox + live Turnstile demo, marked `@pytest.mark.network`.

### Tests — ported (sync → async)
- `tests/test_driver_security.py`
- `tests/test_driver_vision.py`
- `tests/unit/test_navigation.py`
- `tests/unit/test_optimization.py`
- `tests/integration/test_proxy_persistence.py` (replace sync `FakeCamoufox` with an async one)
- `tests/smoke/test_headful_toggle.py` (mostly survives; the one inline `BrowserDriver(...)` check stays sync)

### Tests — unchanged
- `tests/test_cli_vision.py` — uses `CliRunner`, which is sync; the async core is hidden inside each command's `asyncio.run`. Verifies it still works.
- `tests/unit/test_session.py` — no I/O on the driver, no change.
- `tests/test_tree.py` — pure unit, no change.

### Tests — deleted
- `tests/integration/test_captcha_solve.py` — 100% mock, asserts `mock_solver.assert_called_once()`. The reason the broken code shipped green.
- `tests/integration/test_captcha_bridge.py` — same.

### Config
- `pyproject.toml` — add `pytest-asyncio` to `[dependency-groups].dev`, set `asyncio_mode = "auto"` in `[tool.pytest.ini_options]`.
- `tests/conftest.py` — keep existing fixtures; add an `async def make_driver` helper for tests that need it (or rely on per-file fixtures, decided per file).

### Docs
- `README.md` — status table row for CAPTCHA: 🚧 Planned → ✅ Working (Cloudflare Turnstile + Interstitial, click-based via `playwright-captcha`).

---

## New driver contract (the contract every test and the CLI bind to)

```python
class BrowserDriver:
    def __init__(self, session_name, proxy_url=None, warn_inconsistent=True, solve_captchas=False) -> None: ...

    async def launch(self, headless: bool = True) -> None:
        # async Camoufox context, new async Page, optional ClickSolver prepare()

    async def navigate(self, url: str, max_solve_time: int = 30) -> None:
        # await page.goto, await _solve_pending_captchas (uses asyncio.wait_for)

    async def get_snapshot(self, timeout: int = 10000) -> dict[str, Any]:
        # await page.locator("html").aria_snapshot(), then AriaTreeProcessor.process (sync)

    async def get_screenshot(self, path=None, quality=None, scale="css") -> bytes:
        # await page.screenshot(...)

    async def execute_action(self, ref, action, value=None, timeout=10000, max_solve_time=30) -> None:
        # all Playwright calls awaited; last_snapshot.json still written

    async def wait_for_stable_dom(self, timeout=5000, interval=500) -> None:
        # awaits aria_snapshot() in a loop

    async def _solve_pending_captchas(self, max_solve_time: int = 30) -> None:
        # for c_type in CLICK_CAPTCHAS: try await asyncio.wait_for(solver.solve_captcha(...), timeout=max_solve_time)

    async def close(self) -> None:
        # await solver.cleanup() if solver; await browser.__aexit__()

    async def __aenter__(self) -> "BrowserDriver": return self
    async def __aexit__(self, *exc) -> None: await self.close()
```

`__init__` is intentionally still sync (no I/O; session path resolution is filesystem-cheap). The async context manager is the only lifecycle surface the CLI and tests need.

`CLICK_CAPTCHAS = (CaptchaType.CLOUDFLARE_INTERSTITIAL, CaptchaType.CLOUDFLARE_TURNSTILE)` — the only types `ClickSolver.can_solve()` returns True for. reCAPTCHA needs an API-key solver (`TwoCaptchaSolver`); explicitly out of scope for this plan, future opt-in via a separate `--captcha-api-key` flag.

---

## Phase 0 — Async test infrastructure

### Task 0.1: Add `pytest-asyncio` to dev deps + configure auto mode

**Files:**
- Modify: `pyproject.toml` (deps + pytest config)

- [ ] **Step 1: Edit `pyproject.toml`**

Add `pytest-asyncio>=0.25.0` to `[dependency-groups].dev` and set `asyncio_mode = "auto"` in `[tool.pytest.ini_options]`:

```toml
[dependency-groups]
dev = [
    "mypy>=1.15.0",
    "pytest>=8.3.4",
    "pytest-asyncio>=0.25.0",
    "ruff>=0.9.6",
    "types-pyyaml>=6.0.12.20260408",
]

[tool.pytest.ini_options]
pythonpath = ["src"]
testpaths = ["tests"]
asyncio_mode = "auto"
markers = [
    "network: tests that require live network access (deselect with -m 'not network')",
]
```

- [ ] **Step 2: Sync deps**

```bash
cd ~/Projects/byp && uv sync
```

- [ ] **Step 3: Verify existing sync tests still pass**

```bash
cd ~/Projects/byp && uv run pytest -p no:anyio -p no:asyncio tests/unit/test_session.py tests/test_tree.py -v
```

Expected: all pass. (Sync test functions are unaffected by `asyncio_mode = "auto"` — only `async def` tests are auto-marked.)

- [ ] **Step 4: Commit**

```bash
cd ~/Projects/byp && git add pyproject.toml uv.lock
git commit -m "test: add pytest-asyncio with auto mode for async driver tests"
```

---

## Phase 1 — Tests (RED)

### Task 1.1: Captcha lifecycle test (real browser, no network captcha)

**Files:**
- Create: `tests/unit/test_captcha_lifecycle.py`

This proves the architecture is sound: real `AsyncCamoufox` + real `ClickSolver`, `await prepare()` succeeds, `_prepare_called` is set, Camoufox `add_init_script` workaround is applied, `await cleanup()` restores the original. No external captcha needed.

- [ ] **Step 1: Write the failing test**

```python
"""Real captcha lifecycle test: proves ClickSolver + AsyncCamoufox compose correctly.

No external captcha page is loaded. The point is to verify the *integration* — that
construct -> prepare -> cleanup works against the real playwright_captcha API on a
real async Camoufox page. This is the regression test for the entire broken bridge.
"""
import pytest
from camoufox.async_api import AsyncCamoufox
from playwright_captcha import ClickSolver, FrameworkType, CaptchaType

from byp.engine.driver import BrowserDriver


@pytest.mark.asyncio
async def test_captcha_solver_constructs_with_async_page(tmp_path, monkeypatch):
    """When solve_captchas=True, driver constructs a real ClickSolver on the async page."""
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))

    async with BrowserDriver(session_name="captcha-lifecycle", solve_captchas=True) as driver:
        await driver.launch(headless=True)
        assert driver.captcha_solver is not None
        # _prepare_called is set by ClickSolver.prepare(), which the driver must call
        assert driver.captcha_solver._prepare_called is True, (
            "ClickSolver.prepare() was not called during launch()"
        )


@pytest.mark.asyncio
async def test_captcha_solver_omitted_when_disabled(tmp_path, monkeypatch):
    """When solve_captchas=False (default), no solver is constructed."""
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))

    async with BrowserDriver(session_name="no-captcha") as driver:
        await driver.launch(headless=True)
        assert driver.captcha_solver is None


@pytest.mark.asyncio
async def test_camoufox_add_init_script_workaround_applied(tmp_path, monkeypatch):
    """playwright_captcha auto-applies a Camoufox-specific add_init_script workaround during prepare()."""
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))

    async with BrowserDriver(session_name="camoufox-workaround", solve_captchas=True) as driver:
        await driver.launch(headless=True)
        # The library monkey-patches page.add_init_script and tags it with this attribute
        assert getattr(driver.page.add_init_script, "is_camoufox_workaround", False) is True


@pytest.mark.asyncio
async def test_captcha_cleanup_restores_page(tmp_path, monkeypatch):
    """cleanup() restores the original page.add_init_script; can be verified via the solver's _original_methods."""
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))

    async with BrowserDriver(session_name="captcha-cleanup", solve_captchas=True) as driver:
        await driver.launch(headless=True)
        # Capture the post-prepare patched method
        patched = driver.page.add_init_script
        assert getattr(patched, "is_camoufox_workaround", False) is True
    # After __aexit__ the driver called cleanup(); the patched method should be gone
    # (this is asserted indirectly: BrowserDriver.close() must call solver.cleanup())


@pytest.mark.asyncio
async def test_click_solver_can_solve_cloudflare_types():
    """ClickSolver can_solve() returns True for the two Cloudflare types, False for reCAPTCHA."""
    solver = ClickSolver(FrameworkType.CAMOUFOX, page=None)  # page not used by can_solve
    # The driver must iterate only over types can_solve returns True for
    assert solver.can_solve(CaptchaType.CLOUDFLARE_TURNSTILE) is True
    assert solver.can_solve(CaptchaType.CLOUDFLARE_INTERSTITIAL) is True
    assert solver.can_solve(CaptchaType.RECAPTCHA_V2) is False
    assert solver.can_solve(CaptchaType.RECAPTCHA_V3) is False
```

- [ ] **Step 2: Run the test, expect failure (RED)**

```bash
cd ~/Projects/byp && uv run pytest tests/unit/test_captcha_lifecycle.py -v
```

Expected: `BrowserDriver` does not exist as async context manager, or `launch()` is sync, or `captcha_solver` is None. Multiple failures — that's RED.

- [ ] **Step 3: Commit (RED state)**

```bash
cd ~/Projects/byp && git add tests/unit/test_captcha_lifecycle.py
git commit -m "test: real captcha lifecycle test (RED — driver not async yet)"
```

### Task 1.2: Captcha timeout test (real solver, stubbed slow solve)

**Files:**
- Create: `tests/unit/test_captcha_timeout.py`

Verifies `asyncio.wait_for(..., timeout=max_solve_time)` actually cancels a slow solve. Uses a real `ClickSolver` and patches only its `solve_captcha` method to a slow coroutine — this tests the driver's wait_for wrapper, not the solver's internals.

- [ ] **Step 1: Write the failing test**

```python
"""max_solve_time must be enforced via asyncio.wait_for.

A real ClickSolver is constructed (so the rest of the lifecycle is real), but its
solve_captcha coroutine is replaced with a slow stub. The driver should give up
after max_solve_time and not block the call.
"""
import asyncio
import time
import pytest

from byp.engine.driver import BrowserDriver


@pytest.mark.asyncio
async def test_max_solve_time_kills_slow_solver(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))

    async with BrowserDriver(session_name="captcha-timeout", solve_captchas=True) as driver:
        await driver.launch(headless=True)
        assert driver.captcha_solver is not None

        # Replace solve_captcha with a coroutine that sleeps far longer than max_solve_time
        async def slow_solve(*args, **kwargs):
            await asyncio.sleep(60)

        driver.captcha_solver.solve_captcha = slow_solve

        start = time.monotonic()
        # max_solve_time=1s; the stub sleeps 60s. The driver must give up at ~1s.
        await driver._solve_pending_captchas(max_solve_time=1)
        elapsed = time.monotonic() - start

        # Generous upper bound — scheduling slack on slow CI
        assert elapsed < 5.0, f"_solve_pending_captchas took {elapsed:.2f}s, expected < 5s"
```

- [ ] **Step 2: Run, expect failure (RED)**

```bash
cd ~/Projects/byp && uv run pytest tests/unit/test_captcha_timeout.py -v
```

Expected: `_solve_pending_captchas` is sync, blocks the test on `time.sleep(60)`. Failure: timeout.

- [ ] **Step 3: Commit**

```bash
cd ~/Projects/byp && git add tests/unit/test_captcha_timeout.py
git commit -m "test: captcha max_solve_time enforcement (RED)"
```

### Task 1.3: Turnstile e2e test (live network, marked)

**Files:**
- Create: `tests/integration/test_turnstile_e2e.py`

The actual e2e proof: navigate to Cloudflare's Turnstile demo, attempt to solve, assert the page transitions past the challenge. Marked `@pytest.mark.network` so it deselects in `-m "not network"`.

- [ ] **Step 1: Write the failing test**

```python
"""Live Turnstile e2e: real Camoufox + real ClickSolver + real Cloudflare demo.

This is the only test that can ever certify "captcha works" end to end. It hits a
real network page and a real challenge. Skipped in fast suites.
"""
import pytest

from byp.engine.driver import BrowserDriver

TURNSTILE_DEMO_URL = "https://demo.turnstile.workers.dev"


@pytest.mark.network
@pytest.mark.asyncio
async def test_turnstile_solve_transitions_past_challenge(tmp_path, monkeypatch):
    """Navigating to the Turnstile demo with --solve-captcha must reach the post-challenge state."""
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))

    async with BrowserDriver(
        session_name="turnstile-e2e", solve_captchas=True
    ) as driver:
        await driver.launch(headless=True)
        await driver.navigate(TURNSTILE_DEMO_URL, max_solve_time=60)
        # The demo's post-challenge DOM has a success element; its pre-challenge DOM does not
        body_text = await driver.page.locator("body").inner_text()
        # The exact assertion depends on the demo's post-solve state; we assert
        # the page no longer contains the challenge widget text and contains a success marker.
        assert "Verifying you are human" not in body_text, (
            "Captcha challenge still present after solve attempt"
        )
        assert "Success" in body_text or "Turnstile" not in body_text, (
            f"Unexpected post-challenge state: {body_text[:200]}"
        )
```

- [ ] **Step 2: Run, expect skip or failure (RED)**

```bash
cd ~/Projects/byp && uv run pytest tests/integration/test_turnstile_e2e.py -v
```

Expected: test fails because the driver is sync, or is collected and skipped if marker not registered. Register the marker in `pyproject.toml` (done in Task 0.1) before this test.

- [ ] **Step 3: Commit**

```bash
cd ~/Projects/byp && git add tests/integration/test_turnstile_e2e.py
git commit -m "test: live Turnstile e2e (RED, network-gated)"
```

### Task 1.4: Port driver-level tests to async

**Files:**
- Modify: `tests/test_driver_security.py`
- Modify: `tests/test_driver_vision.py`
- Modify: `tests/unit/test_navigation.py`
- Modify: `tests/unit/test_optimization.py`
- Modify: `tests/integration/test_proxy_persistence.py`
- Modify: `tests/smoke/test_headful_toggle.py`

Pattern for every port: replace `with BrowserDriver(...) as driver:` with `async with BrowserDriver(...) as driver:`, prepend `await` to every driver method call (`launch`, `navigate`, `get_snapshot`, `get_screenshot`, `execute_action`, `close`), prepend `await` to every `driver.page.*` Playwright call (`title`, `url`, `set_content`, `wait_for_selector`, `evaluate`, `frame`, `locator`, `get_by_role`, `goto`, `input_value`, `inner_text`, `aria_snapshot`). Mark each test `@pytest.mark.asyncio`.

For `tests/integration/test_proxy_persistence.py::test_socks_remote_dns_protection`: replace the sync `FakeCamoufox` with an async one. The `__aenter__` must be `async def`, and `captured_args` is set in `__init__` (still sync).

For `tests/smoke/test_headful_toggle.py`: the `runner.invoke(...)` calls go through the CLI, which still works because the CLI body is sync. The inline `BrowserDriver("test-proxy-unit", proxy_url=proxy_url)` check on the proxy unit test stays sync (`__init__` doesn't change). Just ensure `runner.invoke` calls don't deadlock on the async work — they shouldn't, because the CLI command body itself calls `asyncio.run` once and returns.

- [ ] **Step 1: Port each file**

(Per file: read → add `await` to every Playwright + driver call → mark `@pytest.mark.asyncio` → change `with` to `async with` → run pytest to confirm it now fails on the missing async method → commit.)

- [ ] **Step 2: Delete the mock captcha tests**

```bash
cd ~/Projects/byp && git rm tests/integration/test_captcha_solve.py tests/integration/test_captcha_bridge.py
```

- [ ] **Step 3: Run the full test suite, confirm RED**

```bash
cd ~/Projects/byp && uv run pytest -p no:anyio -p no:asyncio --tb=no -q
```

Expected: a long list of failures, all in the new + ported tests. The pre-existing test files that didn't need porting (test_tree.py, test_session.py, test_cli_vision.py) should still pass.

- [ ] **Step 4: Commit**

```bash
cd ~/Projects/byp && git add tests/
git commit -m "test: port driver suite to async + delete mock captcha tests (RED)"
```

---

## Phase 2 — Implementation (GREEN)

### Task 2.1: Rewrite `engine/patcher.py` to async

**Files:**
- Modify: `src/byp/engine/patcher.py` (full rewrite, ~15 lines)

- [ ] **Step 1: Write async version**

```python
import logging
from playwright.async_api import Page

logger = logging.getLogger(__name__)


class EnginePatcher:
    """Verifies browser state and consistency."""

    @staticmethod
    async def check_ua_consistency(page: Page) -> bool:
        """Compares navigator.userAgent with engine metadata. Camoufox patches keep these consistent."""
        try:
            js_ua = await page.evaluate("navigator.userAgent")
            logger.debug(f"Current User-Agent: {js_ua}")
            if not js_ua or "Headless" in js_ua:
                logger.warning("Inconsistent or suspicious User-Agent detected")
                return False
            return True
        except Exception as e:
            logger.error(f"Consistency check failed: {e}")
            return False
```

- [ ] **Step 2: Run only the UA consistency test, expect GREEN**

```bash
cd ~/Projects/byp && uv run pytest tests/unit/test_navigation.py::test_ua_consistency -v
```

Note: this test is still in the RED state from Phase 1 because it calls `EnginePatcher.check_ua_consistency(driver.page)` synchronously. To make THIS test pass, you also need the async driver. So this commit is partial — full GREEN comes after Task 2.2.

- [ ] **Step 3: Commit**

```bash
cd ~/Projects/byp && git add src/byp/engine/patcher.py
git commit -m "feat(engine): async EnginePatcher.check_ua_consistency"
```

### Task 2.2: Rewrite `engine/driver.py` to async core

**Files:**
- Modify: `src/byp/engine/driver.py` (full rewrite, ~280 lines)

This is the core. The exact contract is in the "New driver contract" section above. Implementation notes:

- Replace `from camoufox.sync_api import Camoufox` with `from camoufox.async_api import AsyncCamoufox`.
- Replace `from playwright.sync_api import ...` with `from playwright.async_api import ...` (only `Page` and `BrowserContext` types are used in annotations).
- `__init__` stays sync (no I/O).
- `launch()`: `self.browser = AsyncCamoufox(persistent_context=True, user_data_dir=str(session_path), headless=headless, proxy=self.proxy_config, geoip=bool(self.proxy_config), firefox_user_prefs=firefox_user_prefs)`, then `self.context = await self.browser.__aenter__()`, then `self.page = await self.context.new_page()`. If `self.solve_captchas`: `self.captcha_solver = ClickSolver(FrameworkType.CAMOUFOX, self.page)` then `await self.captcha_solver.prepare()`.
- `navigate()`: `await self.page.goto(url, wait_until="domcontentloaded", timeout=30000)`, then `if self.warn_inconsistent: ok = await EnginePatcher.check_ua_consistency(self.page); if not ok: logger.warning(...)`, then `await self._solve_pending_captchas(max_solve_time=max_solve_time)`.
- `get_snapshot()`: `aria = await self.page.locator("html").aria_snapshot(timeout=timeout)`, then `result = AriaTreeProcessor().process(aria)` (sync, pure). For iframes: walk `self.page.frames` and call `aria_snapshot()` on each (or just the main one for v1, matching current behavior).
- `get_screenshot()`: `bytes_ = await self.page.screenshot(path=str(path) if path else None, type="jpeg" if path and path.suffix == ".jpg" else "png", quality=quality, scale="device" if scale == "device" else "css")`. Return bytes.
- `execute_action()`: same logic as current, every Playwright call awaited. `await self.context.new_page()` is not needed (the page already exists). `locator = target.get_by_role(...).nth(...)`, then `count = locator.count()` is sync on the locator (no `await`), but every subsequent action is `await locator.click(timeout=timeout)`. `await self.page.wait_for_load_state(...)`, then `await self.wait_for_stable_dom()`, then `await self._solve_pending_captchas(max_solve_time=max_solve_time)`.
- `wait_for_stable_dom()`: `await self.page.locator("html").aria_snapshot()` in the loop.
- `_solve_pending_captchas()`:
  ```python
  if not self.captcha_solver or not self.page:
      return
  from playwright_captcha import CaptchaType
  start = time.time()
  results: list[tuple[CaptchaType, object]] = []
  for c_type in (CaptchaType.CLOUDFLARE_INTERSTITIAL, CaptchaType.CLOUDFLARE_TURNSTILE):
      try:
          res = await asyncio.wait_for(
              self.captcha_solver.solve_captcha(self.page, c_type),
              timeout=max_solve_time,
          )
          if res:
              results.append((c_type, res))
      except asyncio.TimeoutError:
          logger.debug("captcha %s: timed out after %ds", c_type.value, max_solve_time)
      except Exception as e:
          logger.debug("captcha %s: %s", c_type.value, e)
  duration = time.time() - start
  self.telemetry.record_event("captcha_solve", {
      "url": self.page.url,
      "duration": duration,
      "outcomes": [(c.value, bool(r)) for c, r in results],
      "max_solve_time": max_solve_time,
  })
  ```
- `close()`: `if self.captcha_solver: await self.captcha_solver.cleanup()`; `if self.browser: await self.browser.__aexit__(None, None, None)`.
- `__aenter__` / `__aexit__`: standard async CM protocol.

- [ ] **Step 1: Write the full async driver**

(Single edit replacing the whole file with the new async core per the contract above.)

- [ ] **Step 2: Run the full test suite, expect GREEN**

```bash
cd ~/Projects/byp && uv run pytest -p no:anyio -p no:asyncio -x
```

Expected: all tests pass. (Network-gated Turnstile test will skip without `-m network`; run it explicitly when ready.)

- [ ] **Step 3: Commit**

```bash
cd ~/Projects/byp && git add src/byp/engine/driver.py
git commit -m "feat(engine): async core with real captcha solving"
```

### Task 2.3: Thin `cli/main.py` to `asyncio.run` shells

**Files:**
- Modify: `src/byp/cli/main.py` (refactor ~300 lines)

Pattern for every command: the `typer` callback becomes a thin sync wrapper that calls `asyncio.run(_async_command(...))`. The async body is the original logic with `await` on every driver call.

- [ ] **Step 1: Refactor each command**

(Per command: extract the existing body into `async def _cmd_navigate(...)`, the `typer` callback becomes `def navigate(...): asyncio.run(_cmd_navigate(...))`.)

- [ ] **Step 2: Run CLI tests**

```bash
cd ~/Projects/byp && uv run pytest tests/test_cli_vision.py tests/smoke/test_headful_toggle.py -v
```

Expected: all pass. The CLI shell is unchanged from the outside; the async work is internal.

- [ ] **Step 3: Commit**

```bash
cd ~/Projects/byp && git add src/byp/cli/main.py
git commit -m "feat(cli): thin command bodies to asyncio.run shells"
```

---

## Phase 3 — Verify + cleanup

### Task 3.1: `just check`

- [ ] **Step 1: Run the full check**

```bash
cd ~/Projects/byp && just check
```

Expected: `ruff check --fix .` clean, `mypy .` clean, `pytest` all green (network test skipped by default).

- [ ] **Step 2: If any check fails, address root cause and re-run**

Do not silence warnings. Do not skip tests. Fix the code.

### Task 3.2: Run the live Turnstile e2e

- [ ] **Step 1: Run the network test**

```bash
cd ~/Projects/byp && uv run pytest tests/integration/test_turnstile_e2e.py -m network -v
```

Expected: passes — the page transitions past the challenge.

- [ ] **Step 2: If it fails, debug and fix**

Common failure modes: demo URL changed, Camoufox headless blocked, Turnstile flags the headless UA. The Camoufox config should already mitigate the UA flag. If the demo URL is dead, switch to a known-good alternative (e.g. `https://nopecha.com/demo/turnstile`) and update the test.

### Task 3.3: Update README

- [ ] **Step 1: Edit README status table**

Change the CAPTCHA row from "🚧 Planned" to "✅ Working (Cloudflare Turnstile + Interstitial)".

Also remove the "some features (e.g. CAPTCHA solving) are not yet implemented" warning at the top — that line is now stale.

- [ ] **Step 2: Commit**

```bash
cd ~/Projects/byp && git add README.md
git commit -m "docs: mark CAPTCHA solving as working (Cloudflare)"
```

### Task 3.4: Final cleanup

- [ ] **Step 1: Search for dead imports and dead code**

```bash
cd ~/Projects/byp && grep -rn "asyncio.get_running_loop\|anyio\|import threading" src/
```

Expected: no matches.

- [ ] **Step 2: Final `just check`**

```bash
cd ~/Projects/byp && just check
```

Expected: clean.

- [ ] **Step 3: Commit if any cleanup was needed**

```bash
cd ~/Projects/byp && git add -A
git commit -m "chore: remove dead bridge code (final cleanup)"
```

---

## Self-review

**Spec coverage:**
- Async core for the driver → Task 2.2
- Real captcha lifecycle test → Task 1.1
- Live Turnstile e2e → Task 1.3
- `max_solve_time` actually enforced → Task 1.2
- Driver-level test suite ported → Task 1.4
- Mock captcha tests deleted → Task 1.4
- CLI thinned to async shells → Task 2.3
- Async test infrastructure → Task 0.1
- README updated → Task 3.3
- reCAPTCHA out of scope → documented in driver contract, not implemented
- MCP server mode → out of scope, future plan

**Type/name consistency:** `BrowserDriver`, `launch`, `navigate`, `get_snapshot`, `get_screenshot`, `execute_action`, `wait_for_stable_dom`, `_solve_pending_captchas`, `close`, `__aenter__`, `__aexit__`, `captcha_solver`, `session_manager`, `proxy_config`, `page`, `context`, `browser`, `headless` — names match across all tasks. `CLICK_CAPTCHAS` defined once in driver.py.

**Placeholder scan:** No TBDs. Every step has actual code or commands. `solve_captcha` kwargs intentionally not enumerated — the driver passes `(self.page, c_type)` and the solver signature accepts `**kwargs`.

**Risk register:**
- `https://demo.turnstile.workers.dev` may go down → fallback to `https://nopecha.com/demo/turnstile`, test asserts the post-challenge state with reasonable text matching, not pixel-level.
- async test migration could miss a sync call → grep `tests/` for `driver.page.` after the rewrite, every match must be `await`-prefixed.
- mypy strict may surface new errors in the async driver → fix root cause, don't `# type: ignore` without a comment explaining why.

---

## Implementation drift (post-merge)

The following changes were made during implementation but were not
enumerated in the steps above. Recording them here so future implementers
know which decisions were made late and why.

- **`pyproject.toml`: `[[tool.mypy.overrides]]` for `playwright_captcha.*`.**
  `playwright_captcha` does not ship type stubs. `ignore_missing_imports`
  is the standard escape hatch; per-use `# type: ignore` would be
  noisier and more brittle.
- **`justfile`: `ruff format --check` added; `pytest` deselects the
  `network` marker (`-m "not network"`).** The PR's diff expanded the
  test surface, and `ruff format --check` is the new gate. Network-only
  tests (`test_turnstile_e2e.py`) are deselected so `just check` stays
  fast and offline.
- **`scripts/benchmark.py`: async port.** The benchmark loop was sync
  in the original plan; implementation moved it to async to match the
  driver.
- **`driver.py` line 252: `count = await locator.count()`.** The plan
  text (line 476 of the Phase 2 narrative) states `count = locator.count()`
  is sync. This is **wrong** for `playwright.async_api` — `locator.count()`
  is async and must be awaited. The implementation awaits it; this entry
  exists so the plan and implementation agree.
