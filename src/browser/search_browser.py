"""Search browser for keyword-based post search."""

import re
from typing import Any, Optional
from urllib.parse import quote

from .base_browser import BaseBrowser


class SearchBrowser(BaseBrowser):
    """Browser executor for keyword search."""

    # CSS selectors for Xiaohongshu search page
    SELECTORS = {
        "search_input": "#search-input, [class*='search-input'], input[type='search']",
        "search_button": ".search-btn, [class*='search-btn'], button[type='submit']",
        "result_item": ".note-item, [class*='note-item'], .feeds-item, .search-result-item, section a, [class*='feeds'] a",
        "result_title": ".title, [class*='title'], span, div",
        "result_author": ".author, [class*='author'], .user-name, [class*='name']",
        "result_link": "a",
        "result_likes": ".like .count, [class*='like'] .count, [class*='count']",
    }

    # Search URL template
    SEARCH_URL = "https://www.xiaohongshu.com/search_result?keyword={keyword}"

    async def execute(self, keyword: str, max_results: int = 10) -> dict[str, Any]:
        """Search posts by keyword.

        Args:
            keyword: Search keyword
            max_results: Maximum number of results to return (default 10)

        Returns:
            Dict with search results: keyword, results list, source_url
        """
        result = {
            "keyword": keyword,
            "results": [],
            "source_url": self.SEARCH_URL.format(keyword=quote(keyword)),
            "success": False,
            "error": None,
        }

        try:
            # Navigate directly to search URL
            search_url = self.SEARCH_URL.format(keyword=quote(keyword))
            await self.navigate(search_url)

            # Wait for page to load
            import asyncio
            await asyncio.sleep(3)  # 额外等待页面加载

            # Wait for results to load
            await self.wait_for_selector(
                ".note-item, [class*='note-item'], .feeds-item, .search-result-item, section a",
                timeout=20000,
            )

            # Extract results
            page = await self._ensure_browser()
            result_items = await page.query_selector_all(self.SELECTORS["result_item"])

            results = []
            for item in result_items[:max_results]:
                try:
                    title_elem = await item.query_selector(self.SELECTORS["result_title"])
                    title = await title_elem.text_content() if title_elem else None

                    author_elem = await item.query_selector(self.SELECTORS["result_author"])
                    author = await author_elem.text_content() if author_elem else None

                    link_elem = await item.query_selector(self.SELECTORS["result_link"])
                    link = await link_elem.get_attribute("href") if link_elem else None

                    likes_elem = await item.query_selector(self.SELECTORS["result_likes"])
                    likes_text = await likes_elem.text_content() if likes_elem else None
                    likes = self._parse_count(likes_text)

                    if title:
                        # Make link absolute if needed
                        if link and not link.startswith("http"):
                            link = f"https://www.xiaohongshu.com{link}"

                        results.append({
                            "title": title.strip(),
                            "author": author.strip() if author else None,
                            "link": link,
                            "likes": likes,
                        })
                except Exception:
                    continue

            result["results"] = results
            result["success"] = True

        except Exception as e:
            result["error"] = str(e)

        return result

    def _parse_count(self, text: Optional[str]) -> int:
        """Parse count from text like '1.2万' or '500'."""
        if not text:
            return 0

        text = text.strip().lower()

        # Handle Chinese units
        if "万" in text or "w" in text:
            num = re.search(r"[\d.]+", text)
            if num:
                return int(float(num.group()) * 10000)
        elif "千" in text or "k" in text:
            num = re.search(r"[\d.]+", text)
            if num:
                return int(float(num.group()) * 1000)

        # Plain number
        num = re.search(r"\d+", text)
        return int(num.group()) if num else 0
