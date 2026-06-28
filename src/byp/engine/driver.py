import asyncio
import logging
import time
from pathlib import Path
from typing import Any, Optional, Union, cast

import orjson
from camoufox.async_api import AsyncCamoufox
from playwright.async_api import BrowserContext, Frame, FrameLocator, Page
from playwright_captcha import CaptchaType, ClickSolver, FrameworkType

from byp.core.telemetry import TelemetryManager
from byp.engine.patcher import EnginePatcher
from byp.engine.tree import AriaTreeProcessor
from byp.session.manager import SessionManager
from byp.session.proxy import parse_proxy_url

logger = logging.getLogger(__name__)

# Only types ClickSolver.can_solve() returns True for.
# reCAPTCHA needs an API-key solver (TwoCaptchaSolver) and is out of scope.
CLICK_CAPTCHAS: tuple[CaptchaType, ...] = (
    CaptchaType.CLOUDFLARE_INTERSTITIAL,
    CaptchaType.CLOUDFLARE_TURNSTILE,
)


class BrowserDriver:
    """Orchestrates Camoufox browser instances with persistent sessions."""

    def __init__(
        self,
        session_name: str,
        proxy_url: Optional[str] = None,
        warn_inconsistent: bool = True,
        solve_captchas: bool = False,
    ) -> None:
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
        self.browser: Optional[AsyncCamoufox] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
        self.headless: bool = True
        self.warn_inconsistent = warn_inconsistent

    async def launch(self, headless: bool = True) -> None:
        """Launches the browser with a persistent context."""
        self.headless = headless
        session_path = self.session_manager.get_path()

        logger.info(
            f"Launching Camoufox (session={self.session_manager.name}, headless={headless})"
        )

        # Stealth Hardening pattern: DNS leak protection
        firefox_user_prefs: dict[str, Any] = {}
        if self.proxy_config:
            server = self.proxy_config.get("server", "")
            if isinstance(server, str) and (
                self.proxy_config.get("remote_dns") or server.startswith("socks")
            ):
                firefox_user_prefs["network.proxy.socks_remote_dns"] = True

        self.browser = AsyncCamoufox(  # type: ignore[no-untyped-call]
            persistent_context=True,
            user_data_dir=str(session_path),
            headless=headless,
            proxy=self.proxy_config,
            geoip=bool(self.proxy_config),
            firefox_user_prefs=firefox_user_prefs,
        )

        # AsyncCamoufox returns Browser when persistent_context=False; we always
        # pass True, but the type union forces a cast.
        self.context = cast(BrowserContext, await self.browser.__aenter__())
        self.page = await self.context.new_page()

        if self.solve_captchas:
            assert self.page is not None
            self.captcha_solver = ClickSolver(FrameworkType.CAMOUFOX, self.page)
            await self.captcha_solver.prepare()

    async def navigate(self, url: str, max_solve_time: int = 30) -> None:
        """Navigates to the specified URL and waits for DOM content to load."""
        if not self.page:
            raise RuntimeError("Browser not launched. Call launch() first.")

        logger.info(f"Navigating to {url}")
        try:
            await self.page.goto(url, wait_until="domcontentloaded", timeout=30000)

            if self.warn_inconsistent:
                ok = await EnginePatcher.check_ua_consistency(self.page)
                if not ok:
                    logger.warning(
                        "User-Agent consistency check failed after navigation"
                    )

            await self._solve_pending_captchas(max_solve_time=max_solve_time)
        except Exception as e:
            logger.error(f"Navigation failed: {e}")
            raise

    async def get_snapshot(self, timeout: int = 10000) -> dict[str, Any]:
        """Captures accessibility tree for main frame and all iframes."""
        if not self.page:
            raise RuntimeError("Browser not launched. Call launch() first.")

        await self.wait_for_stable_dom()
        logger.debug("Capturing accessibility snapshot")

        main_snapshot = await self.page.locator("html").aria_snapshot(timeout=timeout)

        frames_snapshots: dict[str, str] = {}
        for frame in self.page.frames:
            if frame == self.page.main_frame:
                continue

            try:
                iframe_elem = await frame.frame_element()
                idx = await self.page.evaluate(
                    """(elem) => {
                    const iframes = Array.from(document.querySelectorAll('iframe'));
                    return iframes.indexOf(elem);
                }""",
                    iframe_elem,
                )

                if idx != -1:
                    snap = await frame.locator("html").aria_snapshot(timeout=timeout)
                    logger.debug(
                        f"Captured snapshot for iframe_{idx} (name={frame.name})"
                    )
                    frames_snapshots[f"iframe_{idx}"] = snap
                    if frame.name:
                        frames_snapshots[frame.name] = snap
            except Exception as e:
                logger.debug(f"Failed to capture snapshot for frame {frame.name}: {e}")

        result = AriaTreeProcessor().process(main_snapshot, frames=frames_snapshots)
        result["timestamp"] = time.time()

        session_path = self.session_manager.get_path()
        snapshot_file = session_path / "last_snapshot.json"
        snapshot_file.write_bytes(orjson.dumps(result, option=orjson.OPT_INDENT_2))

        return result

    async def get_screenshot(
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
        if path and path.suffix.lower() in (".jpg", ".jpeg"):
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

        screenshot_bytes = await self.page.screenshot(**kwargs)
        if path:
            path.write_bytes(screenshot_bytes)
        return screenshot_bytes

    async def execute_action(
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

        session_path = self.session_manager.get_path()
        snapshot_file = session_path / "last_snapshot.json"
        if not snapshot_file.exists():
            raise RuntimeError("No snapshot found. Call get_snapshot() first.")
        snapshot = orjson.loads(snapshot_file.read_bytes())

        mappings = snapshot.get("mappings", {})
        if ref not in mappings:
            raise ValueError(f"Invalid reference: '{ref}'. Not found in last snapshot.")

        node = mappings[ref]
        frame_id = node.get("frame_id", "main")

        target: Union[Page, Frame, FrameLocator]
        if frame_id == "main":
            target = self.page
        else:
            frame_target: Union[Frame, FrameLocator, None] = self.page.frame(
                name=frame_id
            )
            if not frame_target:
                if frame_id.startswith("iframe_"):
                    try:
                        idx = int(frame_id.split("_")[1])
                        iframes = await self.page.locator("iframe").all()
                        if 0 <= idx < len(iframes):
                            frame_target = iframes[idx].content_frame
                    except (ValueError, IndexError):
                        pass

            if not frame_target:
                raise RuntimeError(f"Could not resolve frame: '{frame_id}'")
            target = frame_target

        locator = target.get_by_role(node["role"], name=node["name"]).nth(node["index"])

        count = await locator.count()
        if count != 1:
            raise RuntimeError(
                f"Staleness check failed: element count is {count}, expected 1 for {ref}"
            )
        if not await locator.is_visible():
            raise RuntimeError(f"Staleness check failed: element {ref} is not visible")

        logger.info(
            f"Executing '{action}' on {ref} ({node['role']} '{node['name']}') in frame '{frame_id}'"
        )

        action_arg = value or ""

        if action == "click":
            await locator.click(timeout=timeout)
        elif action == "fill":
            await locator.fill(str(action_arg), timeout=timeout)
        elif action == "type":
            await locator.press_sequentially(str(action_arg), timeout=timeout)
        elif action == "hover":
            await locator.hover(timeout=timeout)
        elif action == "press":
            await locator.press(str(action_arg), timeout=timeout)
        else:
            raise ValueError(f"Unsupported action: '{action}'")

        try:
            await self.page.wait_for_load_state("domcontentloaded", timeout=5000)
        except Exception:
            pass

        await self.wait_for_stable_dom()
        await self._solve_pending_captchas(max_solve_time=max_solve_time)

    async def wait_for_stable_dom(
        self, timeout: int = 5000, interval: int = 500
    ) -> None:
        """Waits until the accessibility tree is stable."""
        if not self.page:
            return

        deadline = time.monotonic() + (timeout / 1000.0)
        last_tree: Optional[str] = None

        while time.monotonic() < deadline:
            try:
                current_tree = await self.page.locator("html").aria_snapshot()
                if current_tree == last_tree and current_tree is not None:
                    logger.debug("DOM tree stable")
                    return
                last_tree = current_tree
                await asyncio.sleep(interval / 1000.0)
            except Exception:
                await asyncio.sleep(interval / 1000.0)

        logger.warning(f"DOM stability wait timed out after {timeout}ms")

    async def _solve_pending_captchas(
        self, max_solve_time: int = 30
    ) -> list[tuple[str, bool]]:
        """Attempts to solve every CLICK_CAPTCHAS type; records per-type outcomes.

        Returns one (captcha_type, success) entry per CLICK_CAPTCHAS member,
        including `False` for timeouts, raised exceptions, and a `None` return
        from the solver. Returned so unit tests can assert on the recording
        logic without parsing telemetry.jsonl.
        """
        if not self.captcha_solver or not self.page:
            return []

        start = time.time()
        outcomes: list[tuple[str, bool]] = []
        for c_type in CLICK_CAPTCHAS:
            try:
                res = await asyncio.wait_for(
                    self.captcha_solver.solve_captcha(self.page, c_type),
                    timeout=max_solve_time,
                )
                outcomes.append((c_type.value, bool(res)))
            except asyncio.TimeoutError:
                logger.debug(
                    f"captcha {c_type.value}: timed out after {max_solve_time}s"
                )
                outcomes.append((c_type.value, False))
            except Exception as e:
                logger.debug(f"captcha {c_type.value}: {e}")
                outcomes.append((c_type.value, False))

        duration = time.time() - start
        self.telemetry.record_event(
            "captcha_solve",
            {
                "url": self.page.url,
                "duration": duration,
                "outcomes": outcomes,
                "max_solve_time": max_solve_time,
            },
        )
        return outcomes

    async def close(self) -> None:
        """Closes the browser and context."""
        if self.captcha_solver:
            try:
                await self.captcha_solver.cleanup()
            except Exception as e:
                logger.debug(f"Error cleaning up captcha solver: {e}")
            self.captcha_solver = None
        if self.browser:
            try:
                await self.browser.__aexit__(None, None, None)
            except Exception as e:
                logger.debug(f"Error closing browser: {e}")
            self.browser = None
            self.context = None
            self.page = None

    async def __aenter__(self) -> "BrowserDriver":
        return self

    async def __aexit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        await self.close()
