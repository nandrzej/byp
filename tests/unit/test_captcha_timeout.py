"""max_solve_time must be enforced via asyncio.wait_for.

A real ClickSolver is constructed (so the rest of the lifecycle is real), but
its solve_captcha coroutine is replaced with a slow stub. The driver must give
up after max_solve_time and not block the call indefinitely.
"""

import asyncio
import time

import pytest

from byp.engine.driver import BrowserDriver


@pytest.mark.asyncio
async def test_max_solve_time_kills_slow_solver(tmp_path, monkeypatch):
    """_solve_pending_captchas must honour max_solve_time via asyncio.wait_for."""
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))

    async with BrowserDriver(
        session_name="captcha-timeout", solve_captchas=True
    ) as driver:
        await driver.launch(headless=True)
        assert driver.captcha_solver is not None

        async def slow_solve(*args, **kwargs):
            await asyncio.sleep(60)

        driver.captcha_solver.solve_captcha = slow_solve

        start = time.monotonic()
        await driver._solve_pending_captchas(max_solve_time=1)
        elapsed = time.monotonic() - start

        # Generous upper bound for CI/scheduling slack
        assert elapsed < 5.0, (
            f"_solve_pending_captchas took {elapsed:.2f}s, expected < 5s"
        )


@pytest.mark.asyncio
async def test_max_solve_time_no_solver_returns_immediately(tmp_path, monkeypatch):
    """Without a solver, _solve_pending_captchas is a no-op (returns fast)."""
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))

    async with BrowserDriver(session_name="captcha-timeout-noop") as driver:
        await driver.launch(headless=True)
        start = time.monotonic()
        await driver._solve_pending_captchas(max_solve_time=30)
        elapsed = time.monotonic() - start
        assert elapsed < 1.0
