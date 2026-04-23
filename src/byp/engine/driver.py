import logging
import orjson
import time
from pathlib import Path
from playwright.sync_api import (
    Page,
    BrowserContext,
    Frame,
    FrameLocator,
    BrowserContext as PWBrowserContext,
)
from typing import Optional, Any, Union
from playwright_captcha import ClickSolver, FrameworkType  # type: ignore[import-untyped]

from camoufox.sync_api import Camoufox
from byp.session.manager import SessionManager
from byp.session.proxy import parse_proxy_url
from byp.engine.patcher import EnginePatcher
from byp.engine.tree import AriaTreeProcessor
from byp.core.telemetry import TelemetryManager

import asyncio

logger = logging.getLogger(__name__)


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

    def get_screenshot(
        self,
        path: Optional[Path] = None,
        quality: Optional[int] = None,
        scale: str = "css",
    ) -> bytes:
        """
        Captures a screenshot of the current page.

        Args:
            path: Path to save the screenshot.
            quality: Quality of the screenshot (0-100). Only applies to jpeg.
            scale: Scale of the screenshot ("css" or "device").

        Returns:
            bytes regardless of whether path is provided.
        """
        if not self.page:
            raise RuntimeError("Browser not launched. Call launch() first.")

        screenshot_type = "png"
        if path and path.suffix.lower() in [".jpg", ".jpeg"]:
            screenshot_type = "jpeg"

        kwargs: dict[str, Any] = {"scale": scale}
        if screenshot_type == "jpeg":
            kwargs["type"] = "jpeg"
            if quality is not None:
                kwargs["quality"] = quality
        elif quality is not None:
            logger.warning(
                "Quality parameter only applies to jpeg screenshots. Ignoring."
            )

        screenshot_bytes = self.page.screenshot(**kwargs)
        if path:
            path.write_bytes(screenshot_bytes)

        return screenshot_bytes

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

        # 6. Post-action wait
        try:
            self.page.wait_for_load_state("domcontentloaded", timeout=5000)
        except Exception:
            # Ignore timeout if page didn't navigate
            pass

        self.wait_for_stable_dom()
        self._solve_pending_captchas(max_solve_time=max_solve_time)

    def wait_for_stable_dom(self, timeout: int = 5000, interval: int = 500) -> None:
        """Waits until the accessibility tree is stable."""
        if not self.page:
            return

        start_time = time.time()
        last_tree = None

        while time.time() - start_time < (timeout / 1000.0):
            try:
                current_tree = self.page.locator("html").aria_snapshot()
                if current_tree == last_tree:
                    logger.debug("DOM tree stable")
                    return
                last_tree = current_tree
                time.sleep(interval / 1000.0)
            except Exception:
                # Page might be navigating or inaccessible
                time.sleep(interval / 1000.0)

        logger.warning(f"DOM stability wait timed out after {timeout}ms")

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

            duration = time.time() - start_time

            duration = time.time() - start_time
            outcome = "success" if result else "none"

            self.telemetry.record_event(
                "captcha_solve",
                {
                    "url": self.page.url,
                    "duration": duration,
                    "outcome": outcome,
                    "max_solve_time": max_solve_time,
                },
            )

            if result:
                logger.info(f"Captcha solving result: {result} (took {duration:.2f}s)")
        except Exception as e:
            duration = time.time() - start_time
            self.telemetry.record_event(
                "captcha_solve",
                {
                    "url": self.page.url,
                    "duration": duration,
                    "outcome": "error",
                    "error": str(e),
                    "max_solve_time": max_solve_time,
                },
            )
            logger.debug(f"Captcha solving attempted but failed or timed out: {e}")

    def close(self) -> None:
        """Closes the browser and context."""
        if self.browser:
            try:
                self.browser.__exit__(None, None, None)
            except Exception as e:
                logger.debug(f"Error closing browser: {e}")
            self.browser = None
            self.context = None
            self.page = None

    def __enter__(self) -> "BrowserDriver":
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        self.close()
