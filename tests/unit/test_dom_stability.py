"""wait_for_stable_dom: ARIA tree is polled until two consecutive snapshots match."""

import pytest

from byp.engine.driver import BrowserDriver


@pytest.mark.asyncio
async def test_dom_stable_after_two_identical_snapshots(tmp_path, monkeypatch):
    """wait_for_stable_dom returns when two consecutive aria_snapshot() calls match."""
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))

    async with BrowserDriver(session_name="dom-stability") as driver:
        await driver.launch(headless=True)
        await driver.navigate("https://example.com")

        # Patch the page locator so we control timing. We assert that
        # wait_for_stable_dom returns within a reasonable bound and that
        # aria_snapshot was called at least twice.
        call_count = 0

        original_locator = driver.page.locator

        def counting_locator(selector):
            if selector == "html":
                loc = original_locator(selector)
                original_snapshot = loc.aria_snapshot

                async def counting_snapshot(*args, **kwargs):
                    nonlocal call_count
                    call_count += 1
                    return await original_snapshot(*args, **kwargs)

                loc.aria_snapshot = counting_snapshot  # type: ignore[method-assign]
                return loc
            return original_locator(selector)

        driver.page.locator = counting_locator  # type: ignore[method-assign]

        await driver.wait_for_stable_dom(timeout=2000, interval=100)
        assert call_count >= 2, f"aria_snapshot called {call_count}x, expected >= 2"
