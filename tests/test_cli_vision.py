import json
import base64
import pytest
from typer.testing import CliRunner
from byp.cli.main import app

runner = CliRunner()


@pytest.fixture
def test_server():
    from http.server import HTTPServer, BaseHTTPRequestHandler
    import threading
    import time

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-type", "text/html")
            self.end_headers()
            if self.path == "/input.html":
                self.wfile.write(
                    b"<html><body><input id='i1'><button id='b1'>Click Me</button></body></html>"
                )
            else:
                self.wfile.write(b"<html><body><h1>Test</h1></body></html>")

        def log_message(self, format, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    port = server.server_port
    url = f"http://127.0.0.1:{port}"

    thread = threading.Thread(target=server.serve_forever)
    thread.daemon = True
    thread.start()

    # Give server a moment to start
    time.sleep(0.1)

    yield url
    server.shutdown()


def test_cli_snapshot(test_server, tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    # Navigate first to establish page context
    runner.invoke(app, ["navigate", test_server, "--session", "cli-test"])

    result = runner.invoke(app, ["snapshot", "--session", "cli-test"])
    assert result.exit_code == 0
    # Output should be valid JSON
    data = json.loads(result.stdout)
    assert "tree" in data
    assert "mappings" in data


def test_cli_snapshot_json_flag(test_server, tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    runner.invoke(app, ["navigate", test_server, "--session", "cli-test"])
    result = runner.invoke(app, ["snapshot", "--session", "cli-test", "--json"])
    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert "tree" in data


def test_cli_screenshot_base64(test_server, tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    runner.invoke(app, ["navigate", test_server, "--session", "cli-test"])
    result = runner.invoke(app, ["screenshot", "--session", "cli-test"])
    assert result.exit_code == 0
    # Should be base64
    base64.b64decode(result.stdout.strip())


def test_cli_screenshot_file(test_server, tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    path = tmp_path / "test.png"
    runner.invoke(app, ["navigate", test_server, "--session", "cli-test"])
    result = runner.invoke(
        app, ["screenshot", "--session", "cli-test", "--path", str(path)]
    )
    assert result.exit_code == 0
    assert path.exists()
    assert "✓ Screenshot saved" in result.stdout


def test_cli_screenshot_json(test_server, tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    runner.invoke(app, ["navigate", test_server, "--session", "cli-test"])
    result = runner.invoke(app, ["screenshot", "--session", "cli-test", "--json"])
    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert "screenshot" in data
    # Should be valid base64
    base64.b64decode(data["screenshot"])


def test_cli_screenshot_file_json(test_server, tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    path = tmp_path / "test_json.png"
    runner.invoke(app, ["navigate", test_server, "--session", "cli-test"])
    result = runner.invoke(
        app, ["screenshot", "--session", "cli-test", "--path", str(path), "--json"]
    )
    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert data["status"] == "success"
    assert data["path"] == str(path)
    assert path.exists()


def test_cli_interaction(test_server, tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    # Navigate to a page with interactive elements
    runner.invoke(
        app, ["navigate", f"{test_server}/input.html", "--session", "cli-test"]
    )
    # Take snapshot to establish mappings
    runner.invoke(app, ["snapshot", "--session", "cli-test"])

    # Find input ref from persisted snapshot
    from byp.session.manager import SessionManager

    session_path = SessionManager("cli-test").get_path()
    snapshot_file = session_path / "last_snapshot.json"
    with open(snapshot_file, "r") as f:
        data = json.load(f)

    input_ref = None
    for ref, mapping in data["mappings"].items():
        if mapping["role"] == "textbox":
            input_ref = ref
            break

    # Fill an input
    result = runner.invoke(app, ["fill", input_ref, "hello", "--session", "cli-test"])
    assert result.exit_code == 0
    assert "✓ Action successful" in result.stdout


def test_cli_interaction_json(test_server, tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    runner.invoke(
        app, ["navigate", f"{test_server}/input.html", "--session", "cli-test"]
    )
    runner.invoke(app, ["snapshot", "--session", "cli-test"])

    # Find button ref from persisted snapshot
    from byp.session.manager import SessionManager

    session_path = SessionManager("cli-test").get_path()
    snapshot_file = session_path / "last_snapshot.json"
    with open(snapshot_file, "r") as f:
        data = json.load(f)

    btn_ref = None
    for ref, mapping in data["mappings"].items():
        if mapping["role"] == "button":
            btn_ref = ref
            break

    result = runner.invoke(app, ["click", btn_ref, "--session", "cli-test", "--json"])
    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert data["status"] == "success"


def test_cli_error_json(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    result = runner.invoke(
        app, ["click", "@nonexistent", "--session", "cli-test", "--json"]
    )
    assert result.exit_code == 1
    data = json.loads(result.stdout)
    assert data["status"] == "error"
    assert "message" in data
