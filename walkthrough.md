# byp: Stability and Stealth Browser Automation Walkthrough

*2026-04-23T16:44:22Z by Showboat 0.6.1*
<!-- showboat-id: 5e5c8b44-7b5f-4fec-9cde-a500abbf535c -->

## Introduction\n\n is a browser automation tool designed for stability and stealth. It builds upon  (a patched Firefox) and  to provide a resilient platform for web scraping and automation, featuring persistent sessions, proxy support, and automatic captcha solving.\n\n### Project Structure\n\n- : Entry point and command-line interface logic.\n- : Core browser orchestration, including , , and .\n- : Persistence management and proxy configuration.\n- : Shared utilities like telemetry.

## Introduction

`byp` is a browser automation tool designed for stability and stealth. It builds upon `Camoufox` (a patched Firefox) and `Playwright` to provide a resilient platform for web scraping and automation, featuring persistent sessions, proxy support, and automatic captcha solving.

### Project Structure

- `src/byp/cli/`: Entry point and command-line interface logic.
- `src/byp/engine/`: Core browser orchestration, including `BrowserDriver`, `EnginePatcher`, and `AriaTreeProcessor`.
- `src/byp/session/`: Persistence management and proxy configuration.
- `src/byp/core/`: Shared utilities like telemetry.

## Session Management

The `SessionManager` handles persistence. It uses `PlatformDirs` to find standard user data directories and ensures that session directories have secure permissions (0700). It also manages a `config.json` file within each session to store persistent settings like `proxy_url`.

```python3
from byp.session.manager import SessionManager; import inspect; print(inspect.getsource(SessionManager.__init__)); print(inspect.getsource(SessionManager.get_path))
```

```output
Traceback (most recent call last):
  File "<string>", line 1, in <module>
    from byp.session.manager import SessionManager; import inspect; print(inspect.getsource(SessionManager.__init__)); print(inspect.getsource(SessionManager.get_path))
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
ModuleNotFoundError: No module named 'byp'
```

## Session Management

The `SessionManager` handles persistence. It uses `PlatformDirs` to find standard user data directories and ensures that session directories have secure permissions (0700). It also manages a `config.json` file within each session to store persistent settings like `proxy_url`.

```bash
sed -n '13,44p' src/byp/session/manager.py
```

```output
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
```

## Browser Engine: `BrowserDriver`

`BrowserDriver` is the heart of the project. It wraps `Camoufox` and `Playwright` to provide a high-level API for navigation and interaction.

### Initialization and Launch
During initialization, it loads or sets session-specific configurations like proxies. The `launch` method configures `Camoufox` with stealth settings (like DNS leak protection via `network.proxy.socks_remote_dns`) and launches a persistent context.

```bash
sed -n '27,118p' src/byp/engine/driver.py
```

```output
class BrowserDriver:
    """Orchestrates Camoufox browser instances with persistent sessions."""

    def __init__(
        self,
        session_name: str,
        proxy_url: Optional[str] = None,
        warn_inconsistent: bool = True,
        solve_captchas: bool = False,
    ):
        self.session_manager = SessionManager(session_name)
        self.telemetry = TelemetryManager(self.session_manager.get_path())
        self.solve_captchas = solve_captchas
        self.captcha_solver: Optional[ClickSolver] = None

        # Proxy Integration pattern: Inherit from session or override and persist
        if proxy_url is None:
            proxy_url = self.session_manager.get_config("proxy_url")
        else:
            self.session_manager.set_config("proxy_url", proxy_url)

        self.proxy_config = parse_proxy_url(proxy_url) if proxy_url else None
        self.browser: Optional[Camoufox] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
        self.headless: bool = True
        self.warn_inconsistent = warn_inconsistent

    def launch(self, headless: bool = True) -> None:
        """Launches the browser with a persistent context."""
        self.headless = headless
        session_path = self.session_manager.get_path()

        logger.info(
            f"Launching Camoufox (session={self.session_manager.name}, headless={headless})"
        )

        # Stealth Hardening pattern: DNS leak protection
        firefox_user_prefs = {}
        if self.proxy_config:
            server = self.proxy_config.get("server", "")
            if isinstance(server, str) and (
                self.proxy_config.get("remote_dns") or server.startswith("socks")
            ):
                firefox_user_prefs["network.proxy.socks_remote_dns"] = True

        self.browser = Camoufox(  # type: ignore[no-untyped-call]
            persistent_context=True,
            user_data_dir=str(session_path),
            headless=headless,
            proxy=self.proxy_config,
            geoip=True if self.proxy_config else False,
            firefox_user_prefs=firefox_user_prefs,
        )

        # Start the context
        # When persistent_context=True, Camoufox.__enter__ returns a BrowserContext
        result = self.browser.__enter__()
        if isinstance(result, (BrowserContext, PWBrowserContext)):
            self.context = result
            self.page = self.context.new_page()

            if self.solve_captchas:
                self.captcha_solver = ClickSolver(
                    FrameworkType.CAMOUFOX,
                    self.page,
                )
        else:
            raise RuntimeError(
                f"Failed to initialize persistent browser context. Got {type(result)}"
            )

    def navigate(self, url: str, max_solve_time: int = 30) -> None:
        """Navigates to the specified URL and waits for DOM content to load."""
        if not self.page:
            raise RuntimeError("Browser not launched. Call launch() first.")

        logger.info(f"Navigating to {url}")
        try:
            self.page.goto(url, wait_until="domcontentloaded", timeout=30000)

            # UA Consistency check
            if self.warn_inconsistent:
                if not EnginePatcher.check_ua_consistency(self.page):
                    logger.warning(
                        "User-Agent consistency check failed after navigation"
                    )

            self._solve_pending_captchas(max_solve_time=max_solve_time)
        except Exception as e:
            logger.error(f"Navigation failed: {e}")
            raise
```

### Accessibility Snapshotting

One unique feature of `byp` is how it handles snapshots. It doesn't just take the main frame's accessibility tree; it recursively gathers trees from all iframes and merges them into a single, unified mapping. This mapping is used for stable element referencing (e.g., `@e1`, `@e2`).

```bash
sed -n '120,171p' src/byp/engine/driver.py
```

```output
    def get_snapshot(self, timeout: int = 10000) -> dict[str, Any]:
        """Captures accessibility tree for main frame and all iframes."""
        if not self.page:
            raise RuntimeError("Browser not launched. Call launch() first.")

        self.wait_for_stable_dom()
        logger.debug("Capturing accessibility snapshot")

        main_snapshot = self.page.locator("html").aria_snapshot(timeout=timeout)

        frames_snapshots = {}
        # Iterate over all frames and find their DOM index for positional mapping
        for frame in self.page.frames:
            if frame == self.page.main_frame:
                continue

            try:
                # Find the index of this frame's element in the list of all iframes
                iframe_elem = frame.frame_element()
                idx = self.page.evaluate(
                    """(elem) => {
                    const iframes = Array.from(document.querySelectorAll('iframe'));
                    return iframes.indexOf(elem);
                }""",
                    iframe_elem,
                )

                if idx != -1:
                    snap = frame.locator("html").aria_snapshot(timeout=timeout)
                    logger.debug(
                        f"Captured snapshot for iframe_{idx} (name={frame.name})"
                    )
                    # Store by index (DOM order)
                    frames_snapshots[f"iframe_{idx}"] = snap
                    # Also store by name if available
                    if frame.name:
                        frames_snapshots[frame.name] = snap
            except Exception as e:
                logger.debug(f"Failed to capture snapshot for frame {frame.name}: {e}")

        processor = AriaTreeProcessor()
        result = processor.process(main_snapshot, frames=frames_snapshots)
        result["timestamp"] = time.time()

        # Save to last_snapshot.json in session directory
        session_path = self.session_manager.get_path()
        snapshot_file = session_path / "last_snapshot.json"

        with open(snapshot_file, "wb") as f:
            f.write(orjson.dumps(result, option=orjson.OPT_INDENT_2))

        return result
```

### Executing Actions

Actions like `click`, `fill`, and `type` use the last captured snapshot to resolve elements. This ensures that the agent interacts with exactly what it "saw" during the snapshot phase, even if the DOM is complex or uses multiple frames. It includes a staleness check to verify the element still exists and is visible before acting.

```bash
sed -n '213,308p' src/byp/engine/driver.py
```

```output
    def execute_action(
        self,
        ref: str,
        action: str,
        value: Optional[str] = None,
        timeout: int = 10000,
        max_solve_time: int = 30,
    ) -> None:
        """
        Executes an action on an element referenced by @eN.

        NOTE: Actions use the last captured snapshot for element resolution.
        If the DOM has changed since get_snapshot(), the wrong element may be targeted.
        Call get_snapshot() again if the page may have changed.
        """
        if not self.page:
            raise RuntimeError("Browser not launched. Call launch() first.")

        # 1. Load last_snapshot.json
        session_path = self.session_manager.get_path()
        snapshot_file = session_path / "last_snapshot.json"
        if not snapshot_file.exists():
            raise RuntimeError("No snapshot found. Call get_snapshot() first.")

        with open(snapshot_file, "rb") as f:
            snapshot = orjson.loads(f.read())

        # 2. Look up ref
        mappings = snapshot.get("mappings", {})
        if ref not in mappings:
            raise ValueError(f"Invalid reference: '{ref}'. Not found in last snapshot.")

        node = mappings[ref]
        frame_id = node.get("frame_id", "main")

        # 3. Resolve frame
        target: Union[Page, Frame, FrameLocator]
        if frame_id == "main":
            target = self.page
        else:
            # Try to find frame by name
            frame_target: Union[Frame, FrameLocator, None] = self.page.frame(
                name=frame_id
            )
            if not frame_target:
                # Try to find frame by positional ID: iframe_N
                if frame_id.startswith("iframe_"):
                    try:
                        idx = int(frame_id.split("_")[1])
                        iframes = self.page.locator("iframe").all()
                        if 0 <= idx < len(iframes):
                            frame_target = iframes[idx].content_frame
                    except (ValueError, IndexError):
                        pass

            if not frame_target:
                raise RuntimeError(f"Could not resolve frame: '{frame_id}'")
            target = frame_target

        # 4. Construct locator
        # We use get_by_role(role, name=name).nth(node["index"])
        locator = target.get_by_role(node["role"], name=node["name"]).nth(node["index"])

        # Staleness check
        if hasattr(locator, "count") and callable(locator.count):
            count = locator.count()
            if count != 1:
                raise RuntimeError(
                    f"Staleness check failed: element count is {count}, expected 1 for {ref}"
                )
        if hasattr(locator, "is_visible") and callable(locator.is_visible):
            if not locator.is_visible():
                raise RuntimeError(
                    f"Staleness check failed: element {ref} is not visible"
                )

        # 5. Execute action
        logger.info(
            f"Executing '{action}' on {ref} ({node['role']} '{node['name']}') in frame '{frame_id}'"
        )

        action_arg = value or ""

        if action == "click":
            locator.click(timeout=timeout)
        elif action == "fill":
            locator.fill(str(action_arg), timeout=timeout)
        elif action == "type":
            locator.press_sequentially(str(action_arg), timeout=timeout)
        elif action == "hover":
            locator.hover(timeout=timeout)
        elif action == "press":
            locator.press(str(action_arg), timeout=timeout)
        else:
            raise ValueError(f"Unsupported action: '{action}'")

```

### Captcha Solving (The Bridge)

`byp` integrates with `playwright-captcha` but includes a complex bridge to handle the asynchronous nature of captcha solvers within a synchronous `Camoufox` environment. It uses a dedicated thread and `anyio` to run the async solver without blocking the main event loop.

```bash
sed -n '341,408p' src/byp/engine/driver.py
```

```output
    def _solve_pending_captchas(self, max_solve_time: int = 30) -> None:
        """Detects and solves captchas if integrated."""
        if not self.captcha_solver or not self.page:
            return

        start_time = time.time()
        try:
            from playwright_captcha import CaptchaType

            async def solve_task_runner():
                if not self.captcha_solver or not self.page:
                    return None

                # For ClickSolver, we need to specify what to solve.
                # In this phase, we'll try to solve common ones: Cloudflare and reCAPTCHA.
                results = []
                for c_type in [
                    CaptchaType.CLOUDFLARE_TURNSTILE,
                    CaptchaType.RECAPTCHA_V2,
                    CaptchaType.CLOUDFLARE_INTERSTITIAL,
                ]:
                    try:
                        # solve_captcha(container, type)
                        res = await self.captcha_solver.solve_captcha(self.page, c_type)
                        if res:
                            results.append((c_type, res))
                    except Exception:
                        continue
                return results

            # Camoufox sync API runs an event loop in the background.
            # We must use that loop to run our coroutine.
            try:
                asyncio.get_running_loop()
                # If we have a running loop (expected in Camoufox sync context),
                # we must use a portal or a thread to run the coroutine in it.
                # Since we are in the SAME thread as the loop, we can't use BlockingPortal
                # easily without deadlock if we block.
                # However, anyio.from_thread.run handles finding the right loop
                # if called from a thread.

                import threading
                import anyio

                result_container = []
                error_container = []

                def in_thread():
                    try:
                        # anyio.run starts its own loop in THIS thread.
                        # This avoids "Already running asyncio in this thread"
                        # because this thread has no loop.
                        res = anyio.run(solve_task_runner)
                        result_container.append(res)
                    except Exception as e:
                        error_container.append(e)

                t = threading.Thread(target=in_thread)
                t.start()
                t.join()

                if error_container:
                    raise error_container[0]
                result = result_container[0] if result_container else None
            except RuntimeError:
                # No running loop.
                import anyio
                result = anyio.run(solve_task_runner)
```

## Potential Issues and Bugs

During the code review, several points of concern were identified:

1. **Deadlock Potential in `_solve_pending_captchas`**: The code tries to manage `asyncio` loops across threads. While `anyio.run` in a new thread is generally safe, the interaction with `Camoufox`'s internal background loop might still be brittle if not perfectly isolated.
2. **Staleness Logic**: The `execute_action` method relies on `last_snapshot.json`. If the page updates between the snapshot and the action, the `nth(index)` locator might target the wrong element or fail. While there is a visibility check, it doesn't guarantee it's the *same* element as before.
3. **Redundant Duration Calculation**: In `_solve_pending_captchas`, `duration = time.time() - start_time` is calculated twice (lines 410 and 412 in `driver.py`).
4. **Error Handling**: Many exceptions are caught and logged but then swallowed or converted to `typer.Exit(code=1)`. This is fine for a CLI but might make debugging complex internal failures harder for developers.

## Conclusion

`byp` provides a powerful abstraction over `Camoufox` and `Playwright`, focusing on stealth and ease of use through its CLI and persistent session management. The accessibility-first approach to element resolution makes it particularly well-suited for agents that need to "see" the page structure clearly.

### Tree Processing: `AriaTreeProcessor`

The `AriaTreeProcessor` takes the raw YAML snapshots from Playwright and transforms them into a structured JSON tree. Its most important job is assigning stable references (`@e1`, `@e2`, etc.) to interactive elements and stitching iframe content into the parent tree.

It uses a recursive `_walk` method to traverse the tree, maintaining counters for each role/name pair to ensure that `.nth(index)` can accurately find the same element later.

```bash
sed -n '17,124p' src/byp/engine/tree.py
```

```output
class AriaTreeProcessor:
    def __init__(self) -> None:
        self.ref_counter = 1
        self.mappings: dict[str, dict[str, Any]] = {}
        self.role_name_counters: dict[str, Counter[tuple[str, str]]] = {}

    def process(
        self, yaml_str: str, frames: Optional[dict[str, str]] = None
    ) -> dict[str, Any]:
        """
        Parses aria_snapshot YAML and returns a JSON tree with @eN references.
        """
        raw_data = yaml.safe_load(yaml_str)
        if raw_data is None:
            return {"tree": [], "mappings": {}}

        if not isinstance(raw_data, (list, dict)):
            raise ValueError(f"Unexpected YAML structure: {type(raw_data).__name__}")

        # Reset counters
        self.ref_counter = 1
        self.mappings = {}
        self.role_name_counters = {"main": Counter()}
        self.iframe_counters: Counter[str] = Counter()

        if not isinstance(raw_data, list):
            raw_data = [raw_data]

        tree = self._walk(raw_data, "main", frames or {})

        return {"tree": tree, "mappings": self.mappings}

    def _walk(
        self, nodes: list[Any], frame_id: str, frames: dict[str, str]
    ) -> list[dict[str, Any]]:
        result = []
        for node in nodes:
            parsed_node = self._parse_node(node)
            if not parsed_node:
                continue

            role = parsed_node["role"]
            name = parsed_node["name"]

            # Assign ref if interactive
            if role in INTERACTIVE_ROLES:
                ref = f"@e{self.ref_counter}"
                self.ref_counter += 1

                # Get index for .nth()
                current_frame_counters = self.role_name_counters.setdefault(
                    frame_id, Counter()
                )
                index = current_frame_counters[(role, name)]
                current_frame_counters[(role, name)] += 1

                parsed_node["ref"] = ref
                self.mappings[ref] = {
                    "role": role,
                    "name": name,
                    "index": index,
                    "frame_id": frame_id,
                }

            # Depth-first: process children (nested in YAML)
            if "raw_children" in parsed_node:
                parsed_node["children"] = self._walk(
                    parsed_node.pop("raw_children"), frame_id, frames
                )

            # Stitch iframes (also acts like children)
            if role == "iframe":
                # Strategy:
                # 1. Try by name if name is provided in snapshot
                # 2. Try by index in current frame: "iframe_N" where N is encounter index

                target_frame_id = None
                if name and name in frames:
                    target_frame_id = name
                else:
                    # Positional lookup: iframe_0, iframe_1, etc.
                    idx = self.iframe_counters[frame_id]
                    self.iframe_counters[frame_id] += 1

                    pos_name = f"iframe_{idx}"
                    if pos_name in frames:
                        target_frame_id = pos_name

                if target_frame_id:
                    frame_yaml = frames[target_frame_id]
                    frame_data = yaml.safe_load(frame_yaml)
                    if frame_data:
                        if not isinstance(frame_data, (list, dict)):
                            raise ValueError(
                                f"Unexpected frame YAML structure: {type(frame_data).__name__}"
                            )
                        if not isinstance(frame_data, list):
                            frame_data = [frame_data]

                        if target_frame_id not in self.role_name_counters:
                            self.role_name_counters[target_frame_id] = Counter()

                        parsed_node["children"] = self._walk(
                            frame_data, target_frame_id, frames
                        )

            result.append(parsed_node)
        return result
```

## Command Line Interface (CLI)

The CLI is built with `Typer` and provides a set of commands that map directly to `BrowserDriver` actions. Most interaction commands (`click`, `type`, `fill`) share a common execution path via `_execute_interaction`.

The CLI also handles session persistence for the URL, allowing the agent to perform a `navigate` command and then follow up with `click` or `snapshot` without specifying the URL again.

```bash
sed -n '62,131p' src/byp/cli/main.py
```

```output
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
    from byp.engine.driver import BrowserDriver

    try:
        driver = BrowserDriver(
            session_name=session, proxy_url=proxy, solve_captchas=solve_captcha
        )
        driver.launch(headless=headless)
        with driver:
            driver.navigate(url, max_solve_time=max_solve_time)
            _save_last_url(session, url)
            if driver.page:
                title = driver.page.title()
                final_url = driver.page.url
                if json_mode:
                    import sys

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
                    console.print(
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
            import sys

            sys.stdout.write(json.dumps({"status": "error", "message": str(e)}) + "\n")
        else:
            console.print(f"[red]Navigation failed: {e}[/red]")
        raise typer.Exit(code=1)
```

```bash
sed -n '363,408p' src/byp/cli/main.py
```

```output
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
    from byp.engine.driver import BrowserDriver

    try:
        driver = BrowserDriver(
            session_name=session, proxy_url=proxy, solve_captchas=solve_captcha
        )
        driver.launch(headless=headless)
        with driver:
            target_url = _get_last_url(session)
            if target_url:
                driver.navigate(target_url, max_solve_time=max_solve_time)
            if text_arg is not None:
                driver.execute_action(
                    ref, action, value=text_arg, max_solve_time=max_solve_time
                )
            else:
                driver.execute_action(ref, action, max_solve_time=max_solve_time)

            if driver.page:
                _save_last_url(session, driver.page.url)

            if json_mode:
                import sys

                sys.stdout.write(json.dumps({"status": "success"}) + "\n")
            else:
                console.print("[green]✓ Action successful[/green]")
    except Exception as e:
        if json_mode:
            import sys

            sys.stdout.write(json.dumps({"status": "error", "message": str(e)}) + "\n")
        else:
            console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(code=1)
```

### Stealth Verification: `EnginePatcher`

`EnginePatcher` provides a simple consistency check for the User-Agent. It verifies that the User-Agent string accessible via JavaScript (`navigator.userAgent`) is not empty and doesn't contain the word "Headless", which is a common tell for automated browsers.

```bash
cat src/byp/engine/patcher.py
```

```output
import logging
from playwright.sync_api import Page

logger = logging.getLogger(__name__)


class EnginePatcher:
    """Verifies browser state and consistency."""

    @staticmethod
    def check_ua_consistency(page: Page) -> bool:
        """
        Compares navigator.userAgent with engine metadata.
        In Camoufox, these should be consistent by default.
        """
        try:
            # Get User-Agent from JavaScript
            js_ua = page.evaluate("navigator.userAgent")

            # Get User-Agent from network headers (if possible, but evaluate is the standard check)
            # Camoufox patches ensure these match.
            logger.debug(f"Current User-Agent: {js_ua}")

            # Basic consistency check: ensures UA is not empty and doesn't contain "Headless"
            # (unless explicitly allowed, but Camoufox should hide this)
            if not js_ua or "Headless" in js_ua:
                logger.warning("Inconsistent or suspicious User-Agent detected")
                return False

            return True
        except Exception as e:
            logger.error(f"Consistency check failed: {e}")
            return False
```
