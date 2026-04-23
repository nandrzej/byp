from unittest.mock import patch, MagicMock
from byp.engine.driver import BrowserDriver
from playwright.sync_api import BrowserContext


def test_captcha_solve_flag_integration() -> None:
    """
    Verifies that passing solve_captchas=True to BrowserDriver
    initializes the ClickSolver.
    """
    with patch("byp.engine.driver.Camoufox") as mock_camoufox:
        # Mock the browser and context
        mock_browser = MagicMock()
        mock_context = MagicMock(spec=BrowserContext)
        mock_page = MagicMock()

        mock_camoufox.return_value = mock_browser
        mock_browser.__enter__.return_value = mock_context
        mock_context.new_page.return_value = mock_page

        # Test with solve_captchas=True
        driver = BrowserDriver(session_name="test-session", solve_captchas=True)
        driver.launch()

        assert driver.solve_captchas is True
        assert driver.captcha_solver is not None

        # Test with solve_captchas=False (default)
        driver_no_solve = BrowserDriver(session_name="test-session-2")
        driver_no_solve.launch()

        assert driver_no_solve.solve_captchas is False
        assert driver_no_solve.captcha_solver is None


def test_solve_pending_captchas_called_on_navigate() -> None:
    """
    Verifies that _solve_pending_captchas is called during navigation.
    """
    with patch("byp.engine.driver.Camoufox") as mock_camoufox:
        mock_browser = MagicMock()
        mock_context = MagicMock(spec=BrowserContext)
        mock_page = MagicMock()

        mock_camoufox.return_value = mock_browser
        mock_browser.__enter__.return_value = mock_context
        mock_context.new_page.return_value = mock_page

        driver = BrowserDriver(session_name="test-session", solve_captchas=True)
        driver.launch()

        with patch.object(driver, "_solve_pending_captchas") as mock_solve:
            driver.navigate("https://example.com")
            mock_solve.assert_called_once()


def test_solve_pending_captchas_called_on_action() -> None:
    """
    Verifies that _solve_pending_captchas is called after an action.
    """
    with patch("byp.engine.driver.Camoufox") as mock_camoufox:
        mock_browser = MagicMock()
        mock_context = MagicMock(spec=BrowserContext)
        mock_page = MagicMock()

        mock_camoufox.return_value = mock_browser
        mock_browser.__enter__.return_value = mock_context
        mock_context.new_page.return_value = mock_page

        driver = BrowserDriver(session_name="test-session", solve_captchas=True)
        driver.launch()

        # Mock snapshot loading for execute_action
        with patch("builtins.open", MagicMock()):
            with patch(
                "byp.engine.driver.orjson.loads",
                return_value={
                    "mappings": {
                        "@e1": {"role": "button", "name": "Click me", "index": 0}
                    }
                },
            ):
                with patch("pathlib.Path.exists", return_value=True):
                    with patch.object(driver, "_solve_pending_captchas") as mock_solve:
                        # Mock locator and count
                        mock_element = MagicMock()
                        mock_element.count.return_value = 1
                        mock_page.get_by_role.return_value.nth.return_value = mock_element

                        driver.execute_action("@e1", "click")
                        # Should be called once in navigate (if called) and once after action.
                        # Here we only care if it's called after the action.
                        assert mock_solve.called
