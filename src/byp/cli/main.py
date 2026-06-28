import asyncio
import base64
import json
import sys
from pathlib import Path
from typing import Optional

import orjson
import typer
from rich.console import Console

from byp import __version__

app = typer.Typer(
    name="byp",
    help="Stability and stealth for browser automation",
    add_completion=False,
)
console = Console()


def version_callback(value: bool) -> None:
    if value:
        console.print(f"byp version: [green]{__version__}[/green]")
        raise typer.Exit()


@app.callback()
def main(
    version: Optional[bool] = typer.Option(
        None, "--version", callback=version_callback, is_eager=True
    ),
) -> None:
    pass


@app.command()
def version() -> None:
    """Show the version and exit."""
    console.print(f"byp version: [green]{__version__}[/green]")


def _get_last_url(session_name: str) -> Optional[str]:
    """Read the last navigated URL from session metadata."""
    from byp.session.manager import SessionManager

    meta_file = SessionManager(session_name).get_path() / "last_url.txt"
    if meta_file.exists():
        return meta_file.read_text().strip() or None
    return None


def _save_last_url(session_name: str, url: str) -> None:
    """Persist the last navigated URL to session metadata."""
    from byp.session.manager import SessionManager

    meta_file = SessionManager(session_name).get_path() / "last_url.txt"
    meta_file.write_text(url)


@app.command()
def navigate(
    url: str = typer.Argument(..., help="Target URL to navigate to"),
    session: str = typer.Option(
        "default", "--session", "-s", help="Session name for persistence"
    ),
    headless: bool = typer.Option(
        True, "--headless/--headful", help="Run browser in headless mode"
    ),
    proxy: Optional[str] = typer.Option(
        None, "--proxy", "-p", help="Proxy URL (scheme://[user:pass@]host:port)"
    ),
    json_mode: bool = typer.Option(False, "--json", help="Output as JSON"),
    solve_captcha: bool = typer.Option(
        False, "--solve-captcha", help="Attempt to solve captchas automatically"
    ),
    max_solve_time: int = typer.Option(
        30, "--max-solve-time", help="Max time (s) for captcha solving"
    ),
) -> None:
    """Navigate to a URL using the stealth engine."""
    asyncio.run(
        _async_navigate(
            url=url,
            session=session,
            headless=headless,
            proxy=proxy,
            json_mode=json_mode,
            solve_captcha=solve_captcha,
            max_solve_time=max_solve_time,
        )
    )


async def _async_navigate(
    url: str,
    session: str,
    headless: bool,
    proxy: Optional[str],
    json_mode: bool,
    solve_captcha: bool,
    max_solve_time: int,
) -> None:
    from byp.engine.driver import BrowserDriver

    try:
        async with BrowserDriver(
            session_name=session, proxy_url=proxy, solve_captchas=solve_captcha
        ) as driver:
            await driver.launch(headless=headless)
            await driver.navigate(url, max_solve_time=max_solve_time)
            _save_last_url(session, url)
            if driver.page:
                title = await driver.page.title()
                final_url = driver.page.url
                if json_mode:
                    sys.stdout.write(
                        json.dumps(
                            {"status": "success", "url": final_url, "title": title}
                        )
                        + "\n"
                    )
                else:
                    console.print(f"[green]✓ Navigated to {url}[/green]")
                    console.print(f"Title: [bold]{title}[/bold]")
                    console.print(f"Final URL: {final_url}")
            else:
                if json_mode:
                    sys.stdout.write(
                        json.dumps(
                            {
                                "status": "error",
                                "message": "Navigation succeeded but page was lost",
                            }
                        )
                    )
                else:
                    console.print("[red]Navigation succeeded but page was lost[/red]")
                raise typer.Exit(code=1)
    except typer.Exit:
        raise
    except Exception as e:
        if json_mode:
            sys.stdout.write(json.dumps({"status": "error", "message": str(e)}) + "\n")
        else:
            console.print(f"[red]Navigation failed: {e}[/red]")
        raise typer.Exit(code=1)


@app.command()
def snapshot(
    session: str = typer.Option(
        "default", "--session", "-s", help="Session name for persistence"
    ),
    url: Optional[str] = typer.Option(
        None, "--url", "-u", help="URL to navigate to before snapshotting"
    ),
    headless: bool = typer.Option(
        True, "--headless/--headful", help="Run browser in headless mode"
    ),
    proxy: Optional[str] = typer.Option(
        None, "--proxy", "-p", help="Proxy URL (scheme://[user:pass@]host:port)"
    ),
    json_mode: bool = typer.Option(False, "--json", help="Output as JSON"),
    solve_captcha: bool = typer.Option(
        False, "--solve-captcha", help="Attempt to solve captchas automatically"
    ),
    max_solve_time: int = typer.Option(
        30, "--max-solve-time", help="Max time (s) for captcha solving"
    ),
) -> None:
    """Capture the accessibility tree of the current page."""
    asyncio.run(
        _async_snapshot(
            session=session,
            url=url,
            headless=headless,
            proxy=proxy,
            json_mode=json_mode,
            solve_captcha=solve_captcha,
            max_solve_time=max_solve_time,
        )
    )


async def _async_snapshot(
    session: str,
    url: Optional[str],
    headless: bool,
    proxy: Optional[str],
    json_mode: bool,
    solve_captcha: bool,
    max_solve_time: int,
) -> None:
    from byp.engine.driver import BrowserDriver

    try:
        async with BrowserDriver(
            session_name=session, proxy_url=proxy, solve_captchas=solve_captcha
        ) as driver:
            await driver.launch(headless=headless)
            target_url = url or _get_last_url(session)
            if target_url:
                await driver.navigate(target_url, max_solve_time=max_solve_time)
            result = await driver.get_snapshot()
            if json_mode:
                sys.stdout.write(orjson.dumps(result).decode() + "\n")
            else:
                console.print(orjson.dumps(result, option=orjson.OPT_INDENT_2).decode())
    except Exception as e:
        if json_mode:
            sys.stdout.write(json.dumps({"status": "error", "message": str(e)}) + "\n")
        else:
            console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(code=1)


@app.command()
def screenshot(
    session: str = typer.Option(
        "default", "--session", "-s", help="Session name for persistence"
    ),
    url: Optional[str] = typer.Option(
        None, "--url", "-u", help="URL to navigate to before screenshotting"
    ),
    path: Optional[Path] = typer.Option(
        None, "--path", help="Path to save the screenshot"
    ),
    quality: Optional[int] = typer.Option(
        None, "--quality", "-q", help="Screenshot quality (0-100), applies only to jpeg"
    ),
    scale: str = typer.Option(
        "css", "--scale", help="Screenshot scale: 'css' or 'device'"
    ),
    headless: bool = typer.Option(
        True, "--headless/--headful", help="Run browser in headless mode"
    ),
    proxy: Optional[str] = typer.Option(
        None, "--proxy", "-p", help="Proxy URL (scheme://[user:pass@]host:port)"
    ),
    json_mode: bool = typer.Option(False, "--json", help="Output as JSON"),
    solve_captcha: bool = typer.Option(
        False, "--solve-captcha", help="Attempt to solve captchas automatically"
    ),
    max_solve_time: int = typer.Option(
        30, "--max-solve-time", help="Max time (s) for captcha solving"
    ),
) -> None:
    """Capture a screenshot of the current page."""
    asyncio.run(
        _async_screenshot(
            session=session,
            url=url,
            path=path,
            quality=quality,
            scale=scale,
            headless=headless,
            proxy=proxy,
            json_mode=json_mode,
            solve_captcha=solve_captcha,
            max_solve_time=max_solve_time,
        )
    )


async def _async_screenshot(
    session: str,
    url: Optional[str],
    path: Optional[Path],
    quality: Optional[int],
    scale: str,
    headless: bool,
    proxy: Optional[str],
    json_mode: bool,
    solve_captcha: bool,
    max_solve_time: int,
) -> None:
    from byp.engine.driver import BrowserDriver

    try:
        async with BrowserDriver(
            session_name=session, proxy_url=proxy, solve_captchas=solve_captcha
        ) as driver:
            await driver.launch(headless=headless)
            target_url = url or _get_last_url(session)
            if target_url:
                await driver.navigate(target_url, max_solve_time=max_solve_time)
            image_bytes = await driver.get_screenshot(
                path=path, quality=quality, scale=scale
            )

            if path:
                if json_mode:
                    sys.stdout.write(
                        json.dumps({"status": "success", "path": str(path)}) + "\n"
                    )
                else:
                    console.print(f"[green]✓ Screenshot saved to {path}[/green]")
            else:
                b64_data = base64.b64encode(image_bytes).decode()
                if json_mode:
                    sys.stdout.write(json.dumps({"screenshot": b64_data}) + "\n")
                else:
                    console.print(b64_data)
    except Exception as e:
        if json_mode:
            sys.stdout.write(json.dumps({"status": "error", "message": str(e)}) + "\n")
        else:
            console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(code=1)


@app.command()
def click(
    ref: str = typer.Argument(..., help="Element reference (e.g., @e1)"),
    session: str = typer.Option(
        "default", "--session", "-s", help="Session name for persistence"
    ),
    headless: bool = typer.Option(
        True, "--headless/--headful", help="Run browser in headless mode"
    ),
    proxy: Optional[str] = typer.Option(
        None, "--proxy", "-p", help="Proxy URL (scheme://[user:pass@]host:port)"
    ),
    json_mode: bool = typer.Option(False, "--json", help="Output as JSON"),
    solve_captcha: bool = typer.Option(
        False, "--solve-captcha", help="Attempt to solve captchas automatically"
    ),
    max_solve_time: int = typer.Option(
        30, "--max-solve-time", help="Max time (s) for captcha solving"
    ),
) -> None:
    """Click on an element."""
    _execute_interaction(
        ref,
        "click",
        session,
        json_mode,
        headless=headless,
        proxy=proxy,
        solve_captcha=solve_captcha,
        max_solve_time=max_solve_time,
    )


@app.command()
def type(
    ref: str = typer.Argument(..., help="Element reference (e.g., @e1)"),
    text: str = typer.Argument(..., help="Text to type"),
    session: str = typer.Option(
        "default", "--session", "-s", help="Session name for persistence"
    ),
    headless: bool = typer.Option(
        True, "--headless/--headful", help="Run browser in headless mode"
    ),
    proxy: Optional[str] = typer.Option(
        None, "--proxy", "-p", help="Proxy URL (scheme://[user:pass@]host:port)"
    ),
    json_mode: bool = typer.Option(False, "--json", help="Output as JSON"),
    solve_captcha: bool = typer.Option(
        False, "--solve-captcha", help="Attempt to solve captchas automatically"
    ),
    max_solve_time: int = typer.Option(
        30, "--max-solve-time", help="Max time (s) for captcha solving"
    ),
) -> None:
    """Type text into an element."""
    _execute_interaction(
        ref,
        "type",
        session,
        json_mode,
        text_arg=text,
        headless=headless,
        proxy=proxy,
        solve_captcha=solve_captcha,
        max_solve_time=max_solve_time,
    )


@app.command()
def fill(
    ref: str = typer.Argument(..., help="Element reference (e.g., @e1)"),
    text: str = typer.Argument(..., help="Text to fill"),
    session: str = typer.Option(
        "default", "--session", "-s", help="Session name for persistence"
    ),
    headless: bool = typer.Option(
        True, "--headless/--headful", help="Run browser in headless mode"
    ),
    proxy: Optional[str] = typer.Option(
        None, "--proxy", "-p", help="Proxy URL (scheme://[user:pass@]host:port)"
    ),
    json_mode: bool = typer.Option(False, "--json", help="Output as JSON"),
    solve_captcha: bool = typer.Option(
        False, "--solve-captcha", help="Attempt to solve captchas automatically"
    ),
    max_solve_time: int = typer.Option(
        30, "--max-solve-time", help="Max time (s) for captcha solving"
    ),
) -> None:
    """Fill an element with text."""
    _execute_interaction(
        ref,
        "fill",
        session,
        json_mode,
        text_arg=text,
        headless=headless,
        proxy=proxy,
        solve_captcha=solve_captcha,
        max_solve_time=max_solve_time,
    )


def _execute_interaction(
    ref: str,
    action: str,
    session: str,
    json_mode: bool,
    text_arg: Optional[str] = None,
    headless: bool = True,
    proxy: Optional[str] = None,
    solve_captcha: bool = False,
    max_solve_time: int = 30,
) -> None:
    asyncio.run(
        _async_execute_interaction(
            ref=ref,
            action=action,
            session=session,
            json_mode=json_mode,
            text_arg=text_arg,
            headless=headless,
            proxy=proxy,
            solve_captcha=solve_captcha,
            max_solve_time=max_solve_time,
        )
    )


async def _async_execute_interaction(
    ref: str,
    action: str,
    session: str,
    json_mode: bool,
    text_arg: Optional[str] = None,
    headless: bool = True,
    proxy: Optional[str] = None,
    solve_captcha: bool = False,
    max_solve_time: int = 30,
) -> None:
    from byp.engine.driver import BrowserDriver

    try:
        async with BrowserDriver(
            session_name=session, proxy_url=proxy, solve_captchas=solve_captcha
        ) as driver:
            await driver.launch(headless=headless)
            target_url = _get_last_url(session)
            if target_url:
                await driver.navigate(target_url, max_solve_time=max_solve_time)
            if text_arg is not None:
                await driver.execute_action(
                    ref, action, value=text_arg, max_solve_time=max_solve_time
                )
            else:
                await driver.execute_action(ref, action, max_solve_time=max_solve_time)

            if driver.page:
                _save_last_url(session, driver.page.url)

            if json_mode:
                sys.stdout.write(json.dumps({"status": "success"}) + "\n")
            else:
                console.print("[green]✓ Action successful[/green]")
    except Exception as e:
        if json_mode:
            sys.stdout.write(json.dumps({"status": "error", "message": str(e)}) + "\n")
        else:
            console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
