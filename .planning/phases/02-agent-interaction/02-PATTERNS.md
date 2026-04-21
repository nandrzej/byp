# Phase 2: Agent Interaction - Pattern Map

**Mapped:** 2026-04-21
**Files analyzed:** 3
**Analogs found:** 2 / 3

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|-------------------|------|-----------|----------------|---------------|
| `src/byp/cli/main.py` | controller | request-response | `src/byp/cli/main.py` (self) | exact |
| `src/byp/engine/driver.py` | service | CRUD / I/O | `src/byp/engine/driver.py` (self) | exact |
| `src/byp/engine/tree.py` | utility | transform | N/A | new role |

## Pattern Assignments

### `src/byp/cli/main.py` (controller, request-response)

**Analog:** `src/byp/cli/main.py` (existing `navigate` command)

**Imports pattern** (lines 1-11):
```python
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
```

**Typer Command pattern** (lines 33-40):
```python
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
```

**Context Management pattern** (lines 53-54):
```python
    with driver:
        with Status(f"[bold blue]Navigating to {url}...[/bold blue]", console=console):
            # ... execution logic ...
```

---

### `src/byp/engine/driver.py` (service, CRUD / I/O)

**Analog:** `src/byp/engine/driver.py` (existing `navigate` method)

**Method signature and logging** (lines 52-57):
```python
    def navigate(self, url: str) -> None:
        """Navigates to the specified URL and waits for DOM content to load."""
        if not self.page:
            raise RuntimeError("Browser not launched. Call launch() first.")
            
        logger.info(f"Navigating to {url}")
```

**Playwright interaction pattern** (lines 58-60):
```python
        try:
            self.page.goto(url, wait_until="domcontentloaded", timeout=30000)
            # ...
        except Exception as e:
            logger.error(f"Navigation failed: {e}")
            raise
```

---

## Shared Patterns

### Typer CLI Output
**Source:** `src/byp/cli/main.py`
**Apply to:** All new subcommands (`snapshot`, `screenshot`, `click`, etc.)
```python
console.print(f"[green]✓ Action successful[/green]")
console.print(f"[red]Error: {message}[/red]")
```

### Browser Session Persistence
**Source:** `src/byp/engine/driver.py`
**Apply to:** Any engine-level logic requiring browser access.
```python
self.browser = Camoufox(
    persistent_context=True,
    user_data_dir=str(session_path),
    # ...
)
```

## No Analog Found

Files with no close match in the codebase (planner should use RESEARCH.md patterns instead):

| File | Role | Data Flow | Reason |
|------|------|-----------|--------|
| `src/byp/engine/tree.py` | utility | transform | No complex DOM-to-JSON transformation logic exists yet. `test_js_accessibility.py` contains a naive JS-based tree walker, but the new logic will use `aria_snapshot` and YAML parsing as per RESEARCH.md. |

## Metadata

**Analog search scope:** `src/byp/cli/`, `src/byp/engine/`
**Files scanned:** 12
**Pattern extraction date:** 2026-04-21
