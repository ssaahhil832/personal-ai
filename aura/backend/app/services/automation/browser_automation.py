from typing import Optional, Any

from app.config import config
from app.utils.logger import aura_logger


class BrowserAutomation:
    def __init__(self, browser_type: str = "chromium"):
        self.browser_type = browser_type
        self._playwright = None
        self._browser = None
        self._context = None
        self._page = None
        self.logger = aura_logger
        self.logger.info(f"Browser automation initialized (type={browser_type})")

    async def _ensure_browser(self):
        if self._page is not None:
            return
        try:
            from playwright.async_api import async_playwright
            self._playwright = await async_playwright().start()
            browser_launcher = {
                "chromium": self._playwright.chromium,
                "firefox": self._playwright.firefox,
                "webkit": self._playwright.webkit,
            }
            launcher = browser_launcher.get(self.browser_type, self._playwright.chromium)
            self._browser = await launcher.launch(
                headless=False,
                channel="chrome" if self.browser_type == "chromium" else None,
                args=["--start-maximized"],
            )
            self._context = await self._browser.new_context(
                viewport={"width": 1280, "height": 800},
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            )
            self._page = await self._context.new_page()
            self.logger.info("Browser launched successfully")
        except ImportError:
            self.logger.warning("playwright not installed, browser automation unavailable")
            raise
        except Exception as e:
            self.logger.error(f"Browser launch failed: {e}")
            raise

    async def launch(self) -> dict:
        try:
            await self._ensure_browser()
            return {"success": True, "message": "Browser opened"}
        except Exception as e:
            return {"success": False, "message": f"Browser launch failed: {e}"}

    async def navigate(self, url: str) -> dict:
        try:
            await self._ensure_browser()
            if not url.startswith("http"):
                url = "https://" + url
            await self._page.goto(url, wait_until="domcontentloaded")
            self.logger.info(f"Navigated to: {url}")
            return {"success": True, "message": f"Navigated to {url}", "url": url}
        except Exception as e:
            return {"success": False, "message": f"Navigation failed: {e}"}

    async def search(self, query: str, engine: str = "google") -> dict:
        try:
            await self._ensure_browser()
            search_urls = {
                "google": f"https://www.google.com/search?q={query}",
                "youtube": f"https://www.youtube.com/results?search_query={query}",
                "bing": f"https://www.bing.com/search?q={query}",
                "duckduckgo": f"https://duckduckgo.com/?q={query}",
            }
            url = search_urls.get(engine.lower(), search_urls["google"])
            await self._page.goto(url, wait_until="domcontentloaded")
            self.logger.info(f"Search {engine}: {query}")
            return {"success": True, "message": f"Searched {engine} for {query}", "url": url}
        except Exception as e:
            return {"success": False, "message": f"Search failed: {e}"}

    async def click(self, selector: str) -> dict:
        try:
            await self._ensure_browser()
            await self._page.click(selector)
            return {"success": True, "message": f"Clicked {selector}"}
        except Exception as e:
            return {"success": False, "message": str(e)}

    async def type(self, selector: str, text: str) -> dict:
        try:
            await self._ensure_browser()
            await self._page.fill(selector, text)
            return {"success": True, "message": f"Typed into {selector}"}
        except Exception as e:
            return {"success": False, "message": str(e)}

    async def get_text(self, selector: str) -> dict:
        try:
            await self._ensure_browser()
            text = await self._page.inner_text(selector)
            return {"success": True, "text": text}
        except Exception as e:
            return {"success": False, "message": str(e)}

    async def screenshot(self) -> dict:
        try:
            await self._ensure_browser()
            import time
            from pathlib import Path
            screenshot_path = config.data_dir / "screenshots"
            screenshot_path.mkdir(exist_ok=True)
            filename = screenshot_path / f"browser_{int(time.time())}.png"
            await self._page.screenshot(path=str(filename), full_page=True)
            return {"success": True, "message": "Screenshot taken", "path": str(filename)}
        except Exception as e:
            return {"success": False, "message": str(e)}

    async def get_tabs(self) -> dict:
        try:
            await self._ensure_browser()
            pages = self._context.pages
            tabs = [{"title": await p.title(), "url": p.url} for p in pages]
            return {"success": True, "tabs": tabs, "count": len(tabs)}
        except Exception as e:
            return {"success": False, "message": str(e)}

    async def close_tab(self) -> dict:
        try:
            await self._ensure_browser()
            if self._page:
                await self._page.close()
                pages = self._context.pages
                self._page = pages[-1] if pages else None
            return {"success": True, "message": "Tab closed"}
        except Exception as e:
            return {"success": False, "message": str(e)}

    async def new_tab(self, url: str = "about:blank") -> dict:
        try:
            await self._ensure_browser()
            self._page = await self._context.new_page()
            if url and url != "about:blank":
                await self._page.goto(url)
            return {"success": True, "message": f"New tab opened"}
        except Exception as e:
            return {"success": False, "message": str(e)}

    async def execute_js(self, script: str) -> dict:
        try:
            await self._ensure_browser()
            result = await self._page.evaluate(script)
            return {"success": True, "result": result}
        except Exception as e:
            return {"success": False, "message": str(e)}

    async def close(self):
        try:
            if self._browser:
                await self._browser.close()
            if self._playwright:
                await self._playwright.stop()
            self._page = None
            self._context = None
            self._browser = None
            self._playwright = None
        except Exception as e:
            self.logger.error(f"Browser close error: {e}")



