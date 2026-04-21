import json
import base64
from typer.testing import CliRunner
from byp.cli.main import app

runner = CliRunner()

def test_cli_snapshot(server_url):
    # We need a browser session to be active or at least initialized
    # Navigate first to have a page
    runner.invoke(app, ["navigate", server_url, "--session", "cli-test"])
    
    result = runner.invoke(app, ["snapshot", "--session", "cli-test"])
    assert result.exit_code == 0
    # Output should be valid JSON
    data = json.loads(result.stdout)
    assert "tree" in data
    assert "mappings" in data

def test_cli_snapshot_json_flag(server_url):
    runner.invoke(app, ["navigate", server_url, "--session", "cli-test"])
    result = runner.invoke(app, ["snapshot", "--session", "cli-test", "--json"])
    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert "tree" in data

def test_cli_screenshot_base64(server_url):
    runner.invoke(app, ["navigate", server_url, "--session", "cli-test"])
    result = runner.invoke(app, ["screenshot", "--session", "cli-test"])
    assert result.exit_code == 0
    # Should be base64
    base64.b64decode(result.stdout.strip())

def test_cli_screenshot_file(server_url, tmp_path):
    path = tmp_path / "test.png"
    runner.invoke(app, ["navigate", server_url, "--session", "cli-test"])
    result = runner.invoke(app, ["screenshot", "--session", "cli-test", "--path", str(path)])
    assert result.exit_code == 0
    assert path.exists()
    assert "[green]✓ Screenshot saved[/green]" in result.stdout

def test_cli_interaction(server_url):
    # Navigate to a page with a button
    runner.invoke(app, ["navigate", f"{server_url}/input.html", "--session", "cli-test"])
    runner.invoke(app, ["snapshot", "--session", "cli-test"])
    
    # Fill an input
    result = runner.invoke(app, ["fill", "@e1", "hello", "--session", "cli-test"])
    assert result.exit_code == 0
    assert "[green]✓ Action successful[/green]" in result.stdout

def test_cli_interaction_json(server_url):
    runner.invoke(app, ["navigate", f"{server_url}/input.html", "--session", "cli-test"])
    runner.invoke(app, ["snapshot", "--session", "cli-test"])
    
    result = runner.invoke(app, ["click", "@e2", "--session", "cli-test", "--json"])
    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert data["status"] == "success"

def test_cli_error_json():
    result = runner.invoke(app, ["click", "@nonexistent", "--session", "cli-test", "--json"])
    assert result.exit_code == 1
    data = json.loads(result.stdout)
    assert data["status"] == "error"
    assert "message" in data
