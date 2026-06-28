import pytest
import pytest_asyncio
from playwright.async_api import TimeoutError
from byp.engine.driver import BrowserDriver


@pytest_asyncio.fixture
async def driver(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    driver = BrowserDriver(session_name="test-security")
    await driver.launch(headless=True)
    yield driver
    await driver.close()


@pytest.mark.asyncio
async def test_execute_action_timeout(driver):
    """Verify that execute_action respects a short timeout."""
    html_content = """
    <html>
      <body>
        <button id="btn" style="display: none">Hidden Button</button>
      </body>
    </html>
    """
    await driver.page.set_content(html_content)
    # Get snapshot while it's there (even if hidden, aria-snapshot might see it if it's not aria-hidden)
    # Actually, hidden elements might not be in aria-snapshot.
    # Let's use a button that is visible but we'll try to click it with a 1ms timeout.

    html_content = "<html><body><button id='btn'>Click Me</button></body></html>"
    await driver.page.set_content(html_content)

    await driver.get_snapshot()

    snapshot = await driver.get_snapshot()
    ref = list(snapshot["mappings"].keys())[0]

    # This should fail if we set a very small timeout,
    # because even for a simple click Playwright does some checks that take > 1ms.
    # However, if it's too fast, it might pass.
    # A better way is to make the element non-interactable (e.g. disabled) and click it.

    await driver.page.evaluate("document.getElementById('btn').disabled = true")

    # Now trying to click it with a short timeout should fail quickly.
    # Default Playwright click waits for it to be enabled.
    with pytest.raises(TimeoutError):
        # We expect to add a timeout parameter to execute_action
        await driver.execute_action(ref, "click", timeout=500)


@pytest.mark.asyncio
async def test_get_snapshot_timeout(driver):
    """Verify that get_snapshot respects a short timeout."""
    await driver.page.goto("about:blank")

    # Try to get snapshot with 1ms timeout.
    # Even for a blank page, aria_snapshot() likely takes more than 1ms.
    with pytest.raises(TimeoutError):
        await driver.get_snapshot(timeout=1)
