import base64
import orjson
from pathlib import Path

import pytest
import pytest_asyncio

from byp.engine.driver import BrowserDriver


@pytest_asyncio.fixture
async def driver(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    driver = BrowserDriver(session_name="test-vision")
    await driver.launch(headless=True)
    yield driver
    await driver.close()


@pytest.mark.asyncio
async def test_snapshot_screenshot(driver):
    """VIS-01, VIS-03: Driver captures snapshot and screenshot."""
    html_content = """
    <html>
      <body>
        <h1>Test Page</h1>
        <button id="b1">Click Me</button>
        <a href="#">Link Here</a>
        <iframe name="subframe" srcdoc='<html><body><button id="b2">Frame Button</button></body></html>'></iframe>
      </body>
    </html>
    """
    await driver.page.set_content(html_content)
    await driver.page.wait_for_selector("iframe[name='subframe']")

    snapshot = await driver.get_snapshot()
    assert "tree" in snapshot
    assert "mappings" in snapshot

    tree_str = str(snapshot["tree"])
    assert "button" in tree_str
    assert "Click Me" in tree_str
    assert "Frame Button" in tree_str

    session_path = driver.session_manager.get_path()
    snapshot_file = session_path / "last_snapshot.json"
    assert snapshot_file.exists()

    with open(snapshot_file, "rb") as f:
        saved_data = orjson.loads(f.read())
        assert saved_data == snapshot

    screenshot_bytes = await driver.get_screenshot()
    assert isinstance(screenshot_bytes, bytes)
    assert len(screenshot_bytes) > 0

    screenshot_path = Path("test_screenshot.png")
    await driver.get_screenshot(path=screenshot_path)
    assert screenshot_path.exists()
    screenshot_path.unlink()


@pytest.mark.asyncio
async def test_execute_action(driver):
    """ACT-01: Driver executes actions via @eN references."""
    frame_html = '<html><body><button id="fbtn" onclick="this.innerText=\'Frame Clicked\'">Frame Button</button></body></html>'
    frame_data_url = (
        f"data:text/html;base64,{base64.b64encode(frame_html.encode()).decode()}"
    )

    html_content = f"""
    <html>
      <body>
        <button id="btn" onclick="this.innerText='Clicked'">Login</button>
        <input id="inp" type="text" oninput="this.setAttribute('data-val', this.value)">
        <iframe name="f1" src="{frame_data_url}"></iframe>
      </body>
    </html>
    """
    await driver.page.set_content(html_content)
    await driver.page.wait_for_selector("iframe[name='f1']")
    frame = driver.page.frame(name="f1")
    await frame.wait_for_selector("#fbtn")

    await driver.get_snapshot()
    snapshot = await driver.get_snapshot()

    login_ref = None
    for ref, mapping in snapshot["mappings"].items():
        if mapping["name"] == "Login" and mapping["frame_id"] == "main":
            login_ref = ref
            break
    assert login_ref is not None

    await driver.execute_action(login_ref, "click")
    assert await driver.page.locator("#btn").inner_text() == "Clicked"

    input_ref = None
    for ref, mapping in snapshot["mappings"].items():
        if mapping["role"] == "textbox" and mapping["frame_id"] == "main":
            input_ref = ref
            break
    assert input_ref is not None

    await driver.execute_action(input_ref, "fill", "hello world")
    assert await driver.page.locator("#inp").get_attribute("data-val") == "hello world"

    frame_btn_ref = None
    for ref, mapping in snapshot["mappings"].items():
        if mapping["name"] == "Frame Button" and mapping["frame_id"] in (
            "f1",
            "iframe_0",
        ):
            frame_btn_ref = ref
            break
    assert frame_btn_ref is not None

    await driver.execute_action(frame_btn_ref, "click")
    frame = driver.page.frame(name="f1")
    assert await frame.locator("#fbtn").inner_text() == "Frame Clicked"
