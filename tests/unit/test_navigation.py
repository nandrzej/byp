from byp.engine.driver import BrowserDriver
from byp.session.manager import SessionManager
import pytest

def test_camoufox_active(tmp_path, monkeypatch):
    """NAV-01: Driver successfully launches Camoufox and navigates."""
    # Mock XDG path to use tmp_path
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    
    driver = BrowserDriver(session_name="test-nav")
    try:
        driver.launch(headless=True)
        driver.navigate("https://example.com")
        assert "Example Domain" in driver.page.title()
        assert driver.page.url.startswith("https://example.com")
    finally:
        driver.close()

def test_headless_toggle(tmp_path, monkeypatch):
    """NAV-02: Support toggling between headless and headful modes."""
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    driver = BrowserDriver(session_name="test-headless")
    driver.launch(headless=True)
    assert driver.headless is True
    driver.close()

def test_ua_consistency(tmp_path, monkeypatch):
    """NAV-03: User-Agent must be consistent with TLS profile."""
    # This will be implemented in Task 2
    pass
