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
    session: Optional[str] = typer.Option(None, "--session", "-s", help="Session name for persistence"),
    headless: bool = typer.Option(True, "--headless/--headful", help="Run browser in headless mode"),
):
    """Navigate to a URL using the stealth engine."""
    console.print(f"Navigating to: [blue]{url}[/blue]")
    if session:
        console.print(f"Using session: [yellow]{session}[/yellow]")
    console.print(f"Mode: {'headless' if headless else 'headful'}")
    # Implementation will follow in subsequent plans
    console.print("[red]Implementation pending (Plan 01-02)[/red]")

if __name__ == "__main__":
    app()
