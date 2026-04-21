import pytest
import shutil
from pathlib import Path

@pytest.fixture(scope="session")
def test_xdg_base(tmp_path_factory):
    """Provides a temporary XDG data directory for testing."""
    tmp_path = tmp_path_factory.mktemp("byp_xdg")
    return tmp_path

@pytest.fixture
def session_dir(test_xdg_base):
    """Provides a unique session directory per test."""
    path = test_xdg_base / "sessions"
    path.mkdir(parents=True, exist_ok=True)
    return path
