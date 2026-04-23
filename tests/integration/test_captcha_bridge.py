import pytest
from unittest.mock import MagicMock, patch
from byp.engine.driver import BrowserDriver
from playwright.sync_api import BrowserContext as PWBrowserContext

def test_captcha_solve_bridge():
    with BrowserDriver(session_name="test-captcha", solve_captchas=True) as driver:
        # Mocking for launch
        with patch("byp.engine.driver.Camoufox") as mock_camoufox:
            mock_browser = MagicMock()
            # Mock it to be an instance of PWBrowserContext to pass the type check
            mock_context = MagicMock(spec=PWBrowserContext)
            mock_page = MagicMock()
            
            mock_camoufox.return_value = mock_browser
            mock_browser.__enter__.return_value = mock_context
            mock_context.new_page.return_value = mock_page
            
            driver.launch()
            
            # Now we mock the solver
            mock_solver = MagicMock()
            driver.captcha_solver = mock_solver
            
            # Mock anyio.from_thread.run to simulate captcha solving
            with patch("anyio.from_thread.run") as mock_run:
                mock_run.return_value = {"status": "solved"}
                
                driver._solve_pending_captchas()
                
                # Verify anyio.from_thread.run was called
                mock_run.assert_called_once()

def test_dom_stability_check():
    with BrowserDriver(session_name="test-stability") as driver:
        with patch("byp.engine.driver.Camoufox") as mock_camoufox:
            mock_browser = MagicMock()
            mock_context = MagicMock(spec=PWBrowserContext)
            mock_page = MagicMock()
            
            mock_camoufox.return_value = mock_browser
            mock_browser.__enter__.return_value = mock_context
            mock_context.new_page.return_value = mock_page
            
            driver.launch()
            
            # Simulate DOM tree stability by returning same snapshot twice
            mock_page.locator.return_value.aria_snapshot.side_effect = ["tree1", "tree1"]
            
            driver.wait_for_stable_dom(timeout=1000, interval=10)
            
            # Should have called aria_snapshot at least twice
            assert mock_page.locator.return_value.aria_snapshot.call_count >= 2
