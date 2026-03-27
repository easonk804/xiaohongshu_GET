"""Base browser module with Playwright integration."""

import asyncio
import random
from abc import ABC, abstractmethod
from typing import Any, Optional

from playwright.async_api import Browser, BrowserContext, Page, async_playwright

from src.config.settings import settings


class BaseBrowser(ABC):
    """Base class for browser executors with Playwright integration."""

    def __init__(self):
        self._playwright = None
        self._browser: Optional[Browser] = None
        self._context: Optional[BrowserContext] = None
        self._page: Optional[Page] = None

    async def _ensure_browser(self) -> Page:
        """Ensure browser is initialized and return page."""
        if self._page is None:
            self._playwright = await async_playwright().start()
            
            # 使用持久化上下文保持登录态
            if settings.chrome_user_data_dir:
                import os
                user_data_dir = os.path.expanduser(settings.chrome_user_data_dir)
                os.makedirs(user_data_dir, exist_ok=True)
                self._context = await self._playwright.chromium.launch_persistent_context(
                    user_data_dir,
                    headless=settings.headless,
                    viewport={"width": 1280, "height": 720},
                    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                    args=[
                        "--disable-blink-features=AutomationControlled",
                        "--disable-infobars",
                    ],
                )
                self._browser = None  # persistent_context 不需要单独的 browser
                # persistent_context 会自动创建一个页面，使用它
                if len(self._context.pages) > 0:
                    self._page = self._context.pages[0]
                else:
                    self._page = await self._context.new_page()
            else:
                self._browser = await self._playwright.chromium.launch(
                    headless=settings.headless,
                    args=[
                        "--disable-blink-features=AutomationControlled",
                        "--disable-infobars",
                    ],
                )
                self._context = await self._browser.new_context(
                    viewport={"width": 1280, "height": 720},
                    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                )
                self._page = await self._context.new_page()
            
            self._page.set_default_timeout(settings.page_timeout)
        return self._page

    async def _random_delay(self) -> None:
        """Add random delay to avoid detection."""
        delay = random.uniform(settings.request_delay_min, settings.request_delay_max)
        await asyncio.sleep(delay)

    async def navigate(self, url: str) -> bool:
        """Navigate to URL with retry logic."""
        page = await self._ensure_browser()
        for attempt in range(settings.max_retries):
            try:
                await self._random_delay()
                await page.goto(url, wait_until="networkidle")
                return True
            except Exception as e:
                if attempt == settings.max_retries - 1:
                    raise RuntimeError(f"Failed to navigate to {url}: {e}") from e
                await asyncio.sleep(settings.retry_delay)
        return False

    async def wait_for_selector(self, selector: str, timeout: int = 10000) -> bool:
        """Wait for selector to appear."""
        page = await self._ensure_browser()
        try:
            await page.wait_for_selector(selector, timeout=timeout)
            return True
        except Exception:
            return False

    async def extract_text(self, selector: str) -> Optional[str]:
        """Extract text content from selector."""
        page = await self._ensure_browser()
        try:
            element = await page.query_selector(selector)
            if element:
                return await element.text_content()
            return None
        except Exception:
            return None

    async def extract_texts(self, selector: str) -> list[str]:
        """Extract text content from multiple elements."""
        page = await self._ensure_browser()
        try:
            elements = await page.query_selector_all(selector)
            texts = []
            for element in elements:
                text = await element.text_content()
                if text:
                    texts.append(text.strip())
            return texts
        except Exception:
            return []

    async def extract_attribute(
        self, selector: str, attribute: str
    ) -> Optional[str]:
        """Extract attribute value from selector."""
        page = await self._ensure_browser()
        try:
            element = await page.query_selector(selector)
            if element:
                return await element.get_attribute(attribute)
            return None
        except Exception:
            return None

    async def close(self) -> None:
        """Close browser resources."""
        if self._page:
            await self._page.close()
        if self._context:
            await self._context.close()
        if self._browser:
            await self._browser.close()
        if self._playwright:
            await self._playwright.stop()
        self._page = None
        self._context = None
        self._browser = None
        self._playwright = None

    @abstractmethod
    async def execute(self, *args, **kwargs) -> dict[str, Any]:
        """Execute browser task. Must be implemented by subclasses."""
        pass
