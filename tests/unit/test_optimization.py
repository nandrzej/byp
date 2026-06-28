import pytest
import os
from byp.engine.driver import BrowserDriver


@pytest.fixture
def session_name(tmp_path):
    # Use a unique session name in a temporary directory
    os.environ["XDG_DATA_HOME"] = str(tmp_path)
    return "test-optimization"


@pytest.mark.asyncio
async def test_type_action(session_name):
    async with BrowserDriver(session_name=session_name) as driver:
        await driver.launch(headless=True)
        # Using data:text/html to avoid external dependencies
        html_content = (
            '<html><body><input type="text" aria-label="test-input"></body></html>'
        )
        await driver.page.set_content(html_content)

        snapshot = await driver.get_snapshot()
        ref = None
        for r, node in snapshot["mappings"].items():
            if node["role"] == "textbox" and node["name"] == "test-input":
                ref = r
                break

        assert ref is not None
        await driver.execute_action(ref, "type", value="hello world")

        value = await driver.page.get_by_role(
            "textbox", name="test-input"
        ).input_value()
        assert value == "hello world"


@pytest.mark.asyncio
async def test_staleness_check(session_name):
    async with BrowserDriver(session_name=session_name) as driver:
        await driver.launch(headless=True)
        html_content = (
            '<html><body><button aria-label="target">Click me</button></body></html>'
        )
        await driver.page.set_content(html_content)

        snapshot = await driver.get_snapshot()
        ref = None
        for r, node in snapshot["mappings"].items():
            if node["name"] == "target":
                ref = r
                break

        assert ref is not None

        # Change the page content to make the element stale
        await driver.page.set_content(
            '<html><body><button aria-label="different">Stale</button></body></html>'
        )

        with pytest.raises(RuntimeError, match="Staleness check failed"):
            await driver.execute_action(ref, "click")


@pytest.mark.asyncio
async def test_screenshot_optimization(session_name, tmp_path):
    async with BrowserDriver(session_name=session_name) as driver:
        await driver.launch(headless=True)
        await driver.page.set_content(
            '<html><body style="background: red; width: 1000px; height: 1000px;"></body></html>'
        )

        # Default screenshot
        full_path = tmp_path / "full.png"
        await driver.get_screenshot(path=full_path)
        full_size = full_path.stat().st_size

        # Optimized screenshot (JPEG with low quality)
        opt_path = tmp_path / "opt.jpg"
        await driver.get_screenshot(path=opt_path, quality=10)
        opt_size = opt_path.stat().st_size

        assert opt_size < full_size
