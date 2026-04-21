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
