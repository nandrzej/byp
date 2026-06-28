"""Captcha lifecycle: solver is constructed iff solve_captchas=True.

The library's ClickSolver.prepare() and cleanup() are library contracts;
the driver only constructs and tears down. Integration is proven by
tests/integration/test_turnstile_e2e.py.
"""

import pytest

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


@pytest.mark.asyncio
async def test_captcha_solver_omitted_when_disabled(tmp_path, monkeypatch):
    """When solve_captchas=False (default), no solver is constructed."""
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))

    async with BrowserDriver(session_name="no-captcha") as driver:
        await driver.launch(headless=True)
        assert driver.captcha_solver is None
