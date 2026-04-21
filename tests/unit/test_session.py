import pytest
import os
from pathlib import Path
from byp.session.manager import SessionManager
from byp.session.proxy import parse_proxy_url

def test_session_manager_path_resolution(test_xdg_base, monkeypatch):
    """SESS-02: Session manager resolves paths correctly within XDG data dir."""
    # Mock platformdirs to use our test fixture
    monkeypatch.setenv("XDG_DATA_HOME", str(test_xdg_base))
    
    manager = SessionManager(name="test-session")
    path = manager.get_path()
    
    assert "test-session" in str(path)
    assert path.is_dir()
    # Check permissions (0o700)
    assert oct(path.stat().st_mode & 0o777) == "0o700"

def test_session_manager_persistence(test_xdg_base, monkeypatch):
    """SESS-01: Multiple instances with same name return the same path."""
    monkeypatch.setenv("XDG_DATA_HOME", str(test_xdg_base))
    
    manager1 = SessionManager(name="persistent")
    path1 = manager1.get_path()
    
    manager2 = SessionManager(name="persistent")
    path2 = manager2.get_path()
    
    assert path1 == path2
    assert path1.exists()

def test_session_manager_invalid_name():
    """Session names must be alphanumeric/dashes only."""
    with pytest.raises(ValueError, match="Invalid session name"):
        SessionManager(name="invalid name!")
    
    with pytest.raises(ValueError, match="Invalid session name"):
        SessionManager(name="invalid@session")

def test_session_manager_list_sessions(test_xdg_base, monkeypatch):
    """Session manager can list existing sessions."""
    monkeypatch.setenv("XDG_DATA_HOME", str(test_xdg_base))
    
    SessionManager(name="session-1").get_path()
    SessionManager(name="session-2").get_path()
    
    sessions = SessionManager.list_sessions()
    assert "session-1" in sessions
    assert "session-2" in sessions

def test_proxy_config_parsing():
    """SESS-03: Proxy URLs are correctly parsed for Camoufox."""
    url = "http://user:pass@proxy.example.com:8080"
    config = parse_proxy_url(url)
    
    assert config["server"] == "http://proxy.example.com:8080"
    assert config["username"] == "user"
    assert config["password"] == "pass"

def test_proxy_config_no_auth():
    """SESS-03: Proxy URLs without auth are handled gracefully."""
    url = "socks5://localhost:9050"
    config = parse_proxy_url(url)
    
    assert config["server"] == "socks5://localhost:9050"
    assert config.get("username") is None
    assert config.get("password") is None

def test_proxy_config_invalid_url():
    """Invalid proxy URLs raise ValueError."""
    with pytest.raises(ValueError, match="Invalid proxy URL"):
        parse_proxy_url("not-a-url")
