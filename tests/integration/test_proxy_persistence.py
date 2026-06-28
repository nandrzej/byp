import pytest

from byp.engine.driver import BrowserDriver
from byp.session.manager import SessionManager


def test_proxy_persistence(tmp_path, monkeypatch):
    # Mock session data path to use tmp_path
    session_name = "test-proxy-sess"

    # We need to ensure SessionManager uses a predictable path for testing
    # Since we can't easily mock PlatformDirs without more complex setup,
    # we'll just use the real one but clean up or use a unique name.
    # Actually, let's just test that it persists and inherits.

    sm = SessionManager(session_name)
    proxy_url = "http://user:pass@1.2.3.4:8080"

    try:
        # 1. Set proxy via driver and verify it's persisted
        driver = BrowserDriver(session_name, proxy_url=proxy_url)
        assert driver.proxy_config["server"] == "http://1.2.3.4:8080"
        assert sm.get_config("proxy_url") == proxy_url

        # 2. Create new driver without proxy and verify it's inherited
        driver2 = BrowserDriver(session_name)
        assert driver2.proxy_config["server"] == "http://1.2.3.4:8080"

        # 3. Override with new proxy
        new_proxy = "socks5://5.6.7.8:1080"
        driver3 = BrowserDriver(session_name, proxy_url=new_proxy)
        assert driver3.proxy_config["server"] == "socks5://5.6.7.8:1080"
        assert sm.get_config("proxy_url") == new_proxy

    finally:
        # Cleanup session config if possible or just use unique names
        import shutil

        path = sm.get_path()
        if path.exists():
            shutil.rmtree(path)


@pytest.mark.asyncio
async def test_socks_remote_dns_protection(monkeypatch):
    """Verify that SOCKS5 proxies trigger remote DNS protection pref."""
    session_name = "test-socks-dns-logic"
    proxy_url = "socks5://127.0.0.1:9050"

    # Spy on Camoufox to capture arguments
    captured_args = {}

    class FakeCamoufox:
        def __init__(self, **kwargs):
            captured_args.update(kwargs)

        async def __aenter__(self):
            # Return a fake context subclassing the async BrowserContext the
            # driver's isinstance guard checks against.
            from playwright.async_api import BrowserContext

            class FakeContext(BrowserContext):
                def __init__(self):
                    pass

                async def new_page(self):
                    return None

            return FakeContext()

        async def __aexit__(self, *args):
            pass

    monkeypatch.setattr("byp.engine.driver.AsyncCamoufox", FakeCamoufox)

    from byp.engine.driver import BrowserDriver

    driver = BrowserDriver(session_name, proxy_url=proxy_url)

    try:
        await driver.launch()

        # Verify remote DNS pref was set
        prefs = captured_args.get("firefox_user_prefs", {})
        assert prefs.get("network.proxy.socks_remote_dns") is True

    finally:
        from byp.session.manager import SessionManager
        import shutil

        sm = SessionManager(session_name)
        path = sm.get_path()
        if path.exists():
            shutil.rmtree(path)
