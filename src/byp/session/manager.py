import logging
import re
import os
import fcntl
import orjson
from pathlib import Path
from platformdirs import PlatformDirs
from typing import Optional, Any

logger = logging.getLogger(__name__)


class SessionManager:
    """Manages session persistence directories using XDG standards."""

    BASE_APP_NAME = "byp"
    BASE_APP_AUTHOR = "byp-project"

    def __init__(self, name: str):
        self._validate_name(name)
        self.name = name
        self.dirs = PlatformDirs(self.BASE_APP_NAME, self.BASE_APP_AUTHOR)
        self.base_path = self.dirs.user_data_path / "sessions"

    def _validate_name(self, name: str) -> None:
        """Ensures session name is alphanumeric with dashes only."""
        if not re.match(r"^[a-zA-Z0-9-]+$", name):
            raise ValueError(
                f"Invalid session name: '{name}'. Must be alphanumeric or dashes."
            )

    def get_path(self) -> Path:
        """Returns the session directory path, creating it with 0700 permissions if needed."""
        session_path = self.base_path / self.name

        if not session_path.exists():
            # Create parents with default permissions, but session dir with 0700
            session_path.parent.mkdir(parents=True, exist_ok=True)
            session_path.mkdir(mode=0o700)
        else:
            # Enforce permissions even if it exists (Rule 2 - Security)
            os.chmod(session_path, 0o700)

        return session_path

    def get_all_config(self) -> dict[str, Any]:
        """Reads config.json from session path, returns empty dict if missing."""
        config_file = self.get_path() / "config.json"
        if not config_file.exists():
            return {}

        try:
            return orjson.loads(config_file.read_bytes())
        except orjson.JSONDecodeError:
            logger.error(f"Corrupted config file at {config_file}")
            return {}
        except Exception as e:
            logger.error(f"Failed to read config file at {config_file}: {e}")
            return {}

    def get_config(self, key: str) -> Optional[Any]:
        """Returns a specific key from session configuration."""
        return self.get_all_config().get(key)

    def set_config(self, key: str, value: Any) -> None:
        """Updates a configuration key and persists to config.json."""
        config_file = self.get_path() / "config.json"
        
        # Ensure file exists so we can lock it
        if not config_file.exists():
            config_file.write_bytes(orjson.dumps({}))

        with open(config_file, "rb+") as f:
            try:
                # Exclusive lock, blocking
                fcntl.flock(f.fileno(), fcntl.LOCK_EX)
                
                # Read
                content = f.read()
                config = orjson.loads(content) if content else {}
                
                # Modify
                config[key] = value
                
                # Write
                f.seek(0)
                f.truncate()
                f.write(orjson.dumps(config, option=orjson.OPT_INDENT_2))
            finally:
                # Release lock
                fcntl.flock(f.fileno(), fcntl.LOCK_UN)

    @classmethod
    def list_sessions(cls) -> list[str]:
        """Lists all existing session names."""
        dirs = PlatformDirs(cls.BASE_APP_NAME, cls.BASE_APP_AUTHOR)
        base_path = dirs.user_data_path / "sessions"

        if not base_path.exists():
            return []

        return [d.name for d in base_path.iterdir() if d.is_dir()]
