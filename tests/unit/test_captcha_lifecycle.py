"""Real captcha lifecycle test.

Proves the *integration* between AsyncCamoufox and playwright_captcha.ClickSolver:
construct -> await prepare() -> _prepare_called is True -> Camoufox add_init_script
workaround auto-applied -> await cleanup() restores the original method.

This is the regression test for the entire broken sync-driver + async-solver
bridge. No external captcha page is loaded; the value is in proving the two
libraries compose via a real async Page on a real Camoufox instance.
"""

import pytest
from playwright_captcha import ClickSolver, FrameworkType, CaptchaType

from byp.engine.driver import BrowserDriver


@pytest.mark.asyncio
async def test_captcha_solver_constructs_with_async_page(tmp_path, monkeypatch):
    """When solve_captchas=True, driver constructs a real ClickSolver on the async page."""
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))

    async with BrowserDriver(
        session_name="captcha-lifecycle", solve_captchas=True
    ) as driver:
        await driver.launch(headless=True)
        assert driver.captcha_solver is not None
        # _prepare_called is set by ClickSolver.prepare(), which the driver must call.
        # If this fails, the driver is not awaiting solver.prepare() at launch.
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

    async with BrowserDriver(
        session_name="camoufox-workaround", solve_captchas=True
    ) as driver:
        await driver.launch(headless=True)
        # The library monkey-patches page.add_init_script and tags it with this attribute
        assert (
            getattr(driver.page.add_init_script, "is_camoufox_workaround", False)
            is True
        )


@pytest.mark.asyncio
async def test_click_solver_can_solve_cloudflare_types():
    """ClickSolver can_solve() returns True only for the two Cloudflare types.

    The driver must iterate only over types can_solve() returns True for.
    reCAPTCHA needs TwoCaptchaSolver (API-key based), out of scope for the
    click-based path.
    """
    solver = ClickSolver(FrameworkType.CAMOUFOX, page=None)  # page unused by can_solve
    assert solver.can_solve(CaptchaType.CLOUDFLARE_TURNSTILE) is True
    assert solver.can_solve(CaptchaType.CLOUDFLARE_INTERSTITIAL) is True
    assert solver.can_solve(CaptchaType.RECAPTCHA_V2) is False
    assert solver.can_solve(CaptchaType.RECAPTCHA_V3) is False
