"""Live Turnstile end-to-end test.

The only test that can ever certify "captcha works" end to end. Real Camoufox
+ real playwright_captcha ClickSolver + real Cloudflare Turnstile demo.

The demo is a login form that renders an *invisible* Turnstile — the
challenge fires only after the user clicks "Sign in". Cloudflare's JS
auto-validates and the page transitions to a success state with
"Turnstile token successfuly validated." The flow exercised is the real
user scenario: navigate -> snapshot -> click -> post-action captcha solve.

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
    """Navigating to the Turnstile demo and clicking Sign in must reach the post-challenge state."""
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))

    async with BrowserDriver(
        session_name="turnstile-e2e", solve_captchas=True
    ) as driver:
        await driver.launch(headless=True)
        await driver.navigate(TURNSTILE_DEMO_URL, max_solve_time=10)

        # The demo's captcha is invisible — it only triggers on form submission.
        # Snapshot to find the Sign in button, then click it; the post-action
        # solve runs inside execute_action().
        snapshot = await driver.get_snapshot()
        sign_in_ref = next(
            (
                ref
                for ref, mapping in snapshot["mappings"].items()
                if mapping.get("name") in ("Sign in", "Sign In")
            ),
            None,
        )
        assert sign_in_ref is not None, "Sign in button not found in snapshot"

        await driver.execute_action(sign_in_ref, "click", max_solve_time=60)

        body_text = await driver.page.locator("body").inner_text()

        assert "Verifying you are human" not in body_text, (
            "Captcha challenge still present after solve attempt"
        )
        # The demo's success state includes the literal "successfuly validated"
        # (sic — Cloudflare's typo) and a JSON body with "success":true.
        # Accept either JSON-with-space or JSON-without-space rendering.
        assert "successfuly validated" in body_text, (
            f"Expected post-challenge success state, got: {body_text[:300]}"
        )
        assert '"success":true' in body_text or '"success": true' in body_text, (
            f"Expected success=true in token response, got: {body_text[:300]}"
        )
