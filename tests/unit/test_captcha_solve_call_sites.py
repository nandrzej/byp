"""Verify _solve_pending_captchas is invoked from navigate() and execute_action()."""

import asyncio
import time

import pytest

from byp.engine.driver import BrowserDriver


@pytest.mark.asyncio
async def test_solve_pending_captchas_called_on_navigate(tmp_path, monkeypatch):
    """navigate() must call _solve_pending_captchas exactly once per call."""
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))

    async with BrowserDriver(
        session_name="call-navigate", solve_captchas=True
    ) as driver:
        await driver.launch(headless=True)

        call_count = 0
        original = driver._solve_pending_captchas

        async def counting_solve(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            return await original(*args, **kwargs)

        driver._solve_pending_captchas = counting_solve  # type: ignore[method-assign]

        await driver.navigate("https://example.com")
        assert call_count == 1, f"expected 1 call, got {call_count}"


@pytest.mark.asyncio
async def test_solve_pending_captchas_called_on_action(tmp_path, monkeypatch):
    """execute_action() must call _solve_pending_captchas exactly once per call."""
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))

    async with BrowserDriver(session_name="call-action", solve_captchas=True) as driver:
        await driver.launch(headless=True)
        await driver.navigate("https://example.com")
        snapshot = await driver.get_snapshot()
        ref = next(iter(snapshot["mappings"]))

        call_count = 0
        original = driver._solve_pending_captchas

        async def counting_solve(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            return await original(*args, **kwargs)

        driver._solve_pending_captchas = counting_solve  # type: ignore[method-assign]

        await driver.execute_action(ref, "click")
        assert call_count == 1, f"expected 1 call, got {call_count}"


@pytest.mark.asyncio
async def test_solve_pending_captchas_records_timeout_as_false(tmp_path, monkeypatch):
    """When solve_captcha times out, the returned outcomes record (type, False)."""
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))

    async with BrowserDriver(
        session_name="call-timeout", solve_captchas=True
    ) as driver:
        await driver.launch(headless=True)
        assert driver.captcha_solver is not None

        async def slow_solve(*_args, **_kwargs):
            await asyncio.sleep(60)

        driver.captcha_solver.solve_captcha = slow_solve  # type: ignore[method-assign]

        start = time.monotonic()
        outcomes = await driver._solve_pending_captchas(max_solve_time=1)
        elapsed = time.monotonic() - start

        # Tight bounds prove asyncio.wait_for fired (not just "returned fast").
        assert 0.5 < elapsed < 2.5, f"elapsed={elapsed:.2f}s, expected ~1s"
        # Every CLICK_CAPTCHAS member must be present and recorded as False.
        assert outcomes, "outcomes must contain one entry per CLICK_CAPTCHAS"
        assert all(success is False for _, success in outcomes), (
            f"all entries should be False, got {outcomes}"
        )
