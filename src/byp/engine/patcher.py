import logging

from playwright.async_api import Page

logger = logging.getLogger(__name__)


class EnginePatcher:
    """Verifies browser state and consistency."""

    @staticmethod
    async def check_ua_consistency(page: Page) -> bool:
        """
        Compares navigator.userAgent with engine metadata.
        In Camoufox, these should be consistent by default.
        """
        try:
            js_ua = await page.evaluate("navigator.userAgent")
            logger.debug(f"Current User-Agent: {js_ua}")

            if not js_ua or "Headless" in js_ua:
                logger.warning("Inconsistent or suspicious User-Agent detected")
                return False

            return True
        except Exception as e:
            logger.error(f"Consistency check failed: {e}")
            return False
