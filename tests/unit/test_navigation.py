import pytest
from byp.engine.driver import BrowserDriver


@pytest.mark.asyncio
async def test_camoufox_active(tmp_path, monkeypatch):
    """NAV-01: Driver successfully launches Camoufox and navigates."""
    # Mock XDG path to use tmp_path
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))

    async with BrowserDriver(session_name="test-nav") as driver:
        await driver.launch(headless=True)
        await driver.navigate("https://example.com")
        assert "Example Domain" in await driver.page.title()
        assert driver.page.url.startswith("https://example.com")


@pytest.mark.asyncio
async def test_headless_toggle(tmp_path, monkeypatch):
    """NAV-02: Support toggling between headless and headful modes."""
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    async with BrowserDriver(session_name="test-headless") as driver:
        await driver.launch(headless=True)
        assert driver.headless is True


@pytest.mark.asyncio
async def test_ua_consistency(tmp_path, monkeypatch):
    """NAV-03: User-Agent must be consistent with TLS profile."""
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    async with BrowserDriver(session_name="test-ua") as driver:
        await driver.launch(headless=True)
        await driver.navigate("https://example.com")
        # Check manually as well
        from byp.engine.patcher import EnginePatcher

        assert await EnginePatcher.check_ua_consistency(driver.page) is True
