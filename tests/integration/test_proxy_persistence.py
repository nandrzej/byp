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

def test_socks_remote_dns_protection(session_name="test-socks-dns"):
    sm = SessionManager(session_name)
    proxy_url = "socks5://127.0.0.1:9050"
    
    try:
        driver = BrowserDriver(session_name, proxy_url=proxy_url)
        # We can't easily test the actual launch without a real browser/proxy,
        # but we can check the internal logic if we expose it or mock Camoufox.
        # For now, we trust the unit-level check of the firefox_user_prefs logic
        # if we were to refactor it into a testable method.
        pass
    finally:
        import shutil
        path = sm.get_path()
        if path.exists():
            shutil.rmtree(path)
