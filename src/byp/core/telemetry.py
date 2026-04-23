import fcntl
import datetime
from pathlib import Path
from typing import Any

import orjson


class TelemetryManager:
    """Manages telemetry events persistence for sessions."""

    def __init__(self, session_path: Path):
        self.session_path = session_path
        self.telemetry_file = session_path / "telemetry.jsonl"

    def record_event(self, event_type: str, metadata: dict[str, Any]) -> None:
        """Records an event to the session's telemetry file."""
        if not self.session_path.exists():
            # Rule 2: Ensure session directory exists if recording event
            # Though BrowserDriver should have ensured it.
            self.session_path.mkdir(parents=True, exist_ok=True, mode=0o700)

        event = {
            "timestamp": datetime.datetime.now(datetime.UTC).isoformat(),
            "session": self.session_path.name,
            "event_type": event_type,
            "metadata": metadata,
        }

        # Ensure file exists for locking
        if not self.telemetry_file.exists():
            self.telemetry_file.touch(mode=0o600)

        with open(self.telemetry_file, "ab") as f:
            try:
                # Exclusive lock for appending
                fcntl.flock(f.fileno(), fcntl.LOCK_EX)
                f.write(orjson.dumps(event, default=str) + b"\n")
            finally:
                fcntl.flock(f.fileno(), fcntl.LOCK_UN)
