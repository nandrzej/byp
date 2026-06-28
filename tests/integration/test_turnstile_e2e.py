"""Live Turnstile end-to-end test.

The only test that can ever certify "captcha works" end to end. Real Camoufox
+ real playwright_captcha ClickSolver + real Cloudflare Turnstile demo.

Marked @pytest.mark.network so it deselects in fast suites. Run explicitly:
    uv run pytest -m network tests/integration/test_turnstile_e2e.py -v
"""

import pytest

from byp.engine.driver import BrowserDriver

# Cloudflare's hosted Turnstile demo. Public, stable for years, no auth.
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

        # Cloudflare's demo shows a "Verifying you are human" message while the
        # challenge is active. After solve, the page transitions to a success state.
        # We assert both: the verifying text is gone AND the page contains a
        # success-style token (the demo writes one to the DOM).
        body_text = await driver.page.locator("body").inner_text()

        assert "Verifying you are human" not in body_text, (
            "Captcha challenge still present after solve attempt"
        )
        # The demo's success page contains the rendered token; if it's missing
        # the solve didn't complete. Be tolerant of the exact wording.
        assert any(
            marker in body_text for marker in ("Success", "Token:", "turnstile")
        ), f"Unexpected post-challenge state: {body_text[:300]}"
