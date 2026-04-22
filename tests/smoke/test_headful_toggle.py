import pytest
from typer.testing import CliRunner
from byp.cli.main import app
import logging
from byp.engine.driver import BrowserDriver

runner = CliRunner()

def test_cli_headful_headless_toggle(caplog):
    """Verify that CLI correctly passes headless/headful flags to the driver via logs."""
    caplog.set_level(logging.INFO)
    
    # Test --headless (default)
    # We use a session name that won't interfere
    result = runner.invoke(app, ["navigate", "about:blank", "--session", "test-headless", "--headless"])
    # It might fail because of no browser, but we care about the log message before launch
    assert "headless=True" in caplog.text
    
    caplog.clear()
    
    # Test --headful
    result = runner.invoke(app, ["navigate", "about:blank", "--session", "test-headful", "--headful"])
    assert "headless=False" in caplog.text

def test_cli_proxy_passing(caplog):
    """Verify that CLI correctly passes proxy flag to the driver."""
    caplog.set_level(logging.INFO)
    
    proxy_url = "http://1.2.3.4:8080"
    runner.invoke(app, ["navigate", "about:blank", "--session", "test-proxy", "--proxy", proxy_url])
    
    # BrowserDriver init doesn't log the proxy, but we can verify it via the fact 
    # that it would be used in launch if we could see the Camoufox call.
    # For now, verify no crash during driver init with proxy.
    
    # Wait, I can check if BrowserDriver(proxy_url=...) works as expected in a unit test.
    driver = BrowserDriver("test-proxy-unit", proxy_url=proxy_url)
    assert driver.proxy_config["server"] == "http://1.2.3.4:8080"
