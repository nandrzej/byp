import typer
import json
import base64
from typing import Optional
from pathlib import Path
from rich.console import Console
from byp import __version__

app = typer.Typer(
    name="byp",
    help="Stability and stealth for browser automation",
    add_completion=False,
)
console = Console()

def version_callback(value: bool):
    if value:
        console.print(f"byp version: [green]{__version__}[/green]")
        raise typer.Exit()

@app.callback()
def main(
    version: Optional[bool] = typer.Option(
        None, "--version", callback=version_callback, is_eager=True, help="Show version and exit"
    )
):
    pass

@app.command()
def version():
    """Show the version and exit."""
    console.print(f"byp version: [green]{__version__}[/green]")

@app.command()
def snapshot(
    session: str = typer.Option("default", "--session", "-s", help="Session name for persistence"),
    json_mode: bool = typer.Option(False, "--json", help="Output as JSON"),
):
    """Capture the accessibility tree of the current page."""
    from byp.engine.driver import BrowserDriver
    import orjson

    try:
        driver = BrowserDriver(session_name=session)
        driver.launch(headless=True) # Always headless for snapshots if not already running
        with driver:
            result = driver.get_snapshot()
            if json_mode:
                console.print(orjson.dumps(result).decode())
            else:
                console.print(orjson.dumps(result, option=orjson.OPT_INDENT_2).decode())
    except Exception as e:
        if json_mode:
            console.print(json.dumps({"status": "error", "message": str(e)}))
        else:
            console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(code=1)

@app.command()
def screenshot(
    session: str = typer.Option("default", "--session", "-s", help="Session name for persistence"),
    path: Optional[Path] = typer.Option(None, "--path", "-p", help="Path to save the screenshot"),
    json_mode: bool = typer.Option(False, "--json", help="Output as JSON"),
):
    """Capture a screenshot of the current page."""
    from byp.engine.driver import BrowserDriver

    try:
        driver = BrowserDriver(session_name=session)
        driver.launch(headless=True)
        with driver:
            image_bytes = driver.get_screenshot(path=path)
            
            if path:
                if json_mode:
                    console.print(json.dumps({"status": "success", "path": str(path)}))
                else:
                    console.print(f"[green]✓ Screenshot saved to {path}[/green]")
            else:
                b64_data = base64.b64encode(image_bytes).decode()
                if json_mode:
                    console.print(json.dumps({"screenshot": b64_data}))
                else:
                    console.print(b64_data)
    except Exception as e:
        if json_mode:
            console.print(json.dumps({"status": "error", "message": str(e)}))
        else:
            console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(code=1)

@app.command()
def click(
    ref: str = typer.Argument(..., help="Element reference (e.g., @e1)"),
    session: str = typer.Option("default", "--session", "-s", help="Session name for persistence"),
    json_mode: bool = typer.Option(False, "--json", help="Output as JSON"),
):
    """Click on an element."""
    _execute_interaction(ref, "click", session, json_mode)

@app.command()
def type(
    ref: str = typer.Argument(..., help="Element reference (e.g., @e1)"),
    text: str = typer.Argument(..., help="Text to type"),
    session: str = typer.Option("default", "--session", "-s", help="Session name for persistence"),
    json_mode: bool = typer.Option(False, "--json", help="Output as JSON"),
):
    """Type text into an element."""
    _execute_interaction(ref, "type", session, json_mode, text)

@app.command()
def fill(
    ref: str = typer.Argument(..., help="Element reference (e.g., @e1)"),
    text: str = typer.Argument(..., help="Text to fill"),
    session: str = typer.Option("default", "--session", "-s", help="Session name for persistence"),
    json_mode: bool = typer.Option(False, "--json", help="Output as JSON"),
):
    """Fill an element with text."""
    _execute_interaction(ref, "fill", session, json_mode, text)

def _execute_interaction(ref: str, action: str, session: str, json_mode: bool, *args):
    from byp.engine.driver import BrowserDriver
    try:
        driver = BrowserDriver(session_name=session)
        driver.launch(headless=True)
        with driver:
            driver.execute_action(ref, action, *args)
            if json_mode:
                console.print(json.dumps({"status": "success"}))
            else:
                console.print("[green]✓ Action successful[/green]")
    except Exception as e:
        if json_mode:
            console.print(json.dumps({"status": "error", "message": str(e)}))
        else:
            console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(code=1)

@app.command()
def navigate(
    url: str = typer.Argument(..., help="Target URL to navigate to"),
    session: str = typer.Option("default", "--session", "-s", help="Session name for persistence"),
    headless: bool = typer.Option(True, "--headless/--headful", help="Run browser in headless mode"),
    proxy: Optional[str] = typer.Option(None, "--proxy", "-p", help="Proxy URL (scheme://[user:pass@]host:port)"),
):
    """Navigate to a URL using the stealth engine."""
    from byp.engine.driver import BrowserDriver
    from rich.status import Status

    with Status(f"[bold green]Launching stealth engine (session: {session})...[/bold green]", console=console):
        try:
            driver = BrowserDriver(session_name=session, proxy_url=proxy)
            driver.launch(headless=headless)
        except Exception as e:
            console.print(f"[red]Failed to launch engine: {e}[/red]")
            raise typer.Exit(code=1)

    with driver:
        with Status(f"[bold blue]Navigating to {url}...[/bold blue]", console=console):
            try:
                driver.navigate(url)
                if driver.page:
                    title = driver.page.title()
                    final_url = driver.page.url
                    console.print(f"[green]✓ Navigated to {url}[/green]")
                    console.print(f"Title: [bold]{title}[/bold]")
                    console.print(f"Final URL: {final_url}")
                else:
                    console.print("[red]Navigation succeeded but page was lost[/red]")
            except Exception as e:
                console.print(f"[red]Navigation failed: {e}[/red]")
                raise typer.Exit(code=1)

if __name__ == "__main__":
    app()
