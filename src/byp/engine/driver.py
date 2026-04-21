import logging
from typing import Optional, Any

from camoufox.sync_api import Camoufox
from playwright.sync_api import Page, BrowserContext

from byp.session.manager import SessionManager
from byp.session.proxy import parse_proxy_url
from byp.engine.patcher import EnginePatcher

logger = logging.getLogger(__name__)

class BrowserDriver:
    """Orchestrates Camoufox browser instances with persistent sessions."""
    
    def __init__(self, session_name: str, proxy_url: Optional[str] = None, warn_inconsistent: bool = True):
        self.session_manager = SessionManager(session_name)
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
        
        logger.info(f"Launching Camoufox (session={self.session_manager.name}, headless={headless})")
        
        self.browser = Camoufox(
            persistent_context=True,
            user_data_dir=str(session_path),
            headless=headless,
            proxy=self.proxy_config,
            geoip=True if self.proxy_config else False,
        )
        
        # Start the context
        # When persistent_context=True, Camoufox.__enter__ returns a BrowserContext
        result = self.browser.__enter__()
        if isinstance(result, BrowserContext):
            self.context = result
            self.page = self.context.new_page()
        else:
            raise RuntimeError("Failed to initialize persistent browser context")

    def navigate(self, url: str) -> None:
        """Navigates to the specified URL and waits for DOM content to load."""
        if not self.page:
            raise RuntimeError("Browser not launched. Call launch() first.")
            
        logger.info(f"Navigating to {url}")
        try:
            self.page.goto(url, wait_until="domcontentloaded", timeout=30000)
            
            # UA Consistency check
            if self.warn_inconsistent:
                if not EnginePatcher.check_ua_consistency(self.page):
                    logger.warning("User-Agent consistency check failed after navigation")
        except Exception as e:
            logger.error(f"Navigation failed: {e}")
            raise

    def close(self) -> None:
        """Closes the browser and context."""
        if self.browser:
            self.browser.__exit__(None, None, None)
            self.browser = None
            self.context = None
            self.page = None

    def __enter__(self) -> "BrowserDriver":
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        self.close()
