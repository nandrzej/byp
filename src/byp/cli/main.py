import typer
from typing import Optional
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
