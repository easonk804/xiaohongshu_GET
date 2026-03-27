"""Post browser for extracting post details."""

import re
from typing import Any, Optional

from .base_browser import BaseBrowser


class PostBrowser(BaseBrowser):
    """Browser executor for post detail extraction."""

    # CSS selectors for Xiaohongshu post page
    SELECTORS = {
        "title": ".note-content .title, .note-item .title, [class*='title']",
        "content": ".note-content .desc, .note-item .desc, [class*='desc']",
        "likes": ".like-wrapper .count, [class*='like'] .count, .interact-container .like-count",
        "collects": ".collect-wrapper .count, [class*='collect'] .count",
        "comments": ".chat-wrapper .count, [class*='chat'] .count, .interact-container .comment-count",
        "publish_time": ".date, [class*='date'], .note-content .date",
        "images": ".swiper-slide img, .note-image img, [class*='image'] img",
        "author_name": ".author-wrapper .username, [class*='author'] .username, .user-name",
        "author_link": ".author-wrapper a, [class*='author'] a",
    }

    async def execute(self, url: str) -> dict[str, Any]:
        """Extract post details from URL.

        Args:
            url: Xiaohongshu post URL (xhslink.com or xiaohongshu.com)

        Returns:
            Dict with post details: title, content, likes, collects, comments,
            publish_time, image_count, author_name, author_link, source_url
        """
        result = {
            "title": None,
            "content": None,
            "likes": 0,
            "collects": 0,
            "comments": 0,
            "publish_time": None,
            "image_count": 0,
            "author_name": None,
            "author_link": None,
            "source_url": url,
            "success": False,
            "error": None,
        }

        try:
            # Navigate to the post page
            await self.navigate(url)

            # Wait for content to load
            await self.wait_for_selector(".note-content, .note-item, [class*='note']", timeout=15000)

            # Extract title
            title = await self.extract_text(self.SELECTORS["title"])
            result["title"] = title.strip() if title else None

            # Extract content
            content = await self.extract_text(self.SELECTORS["content"])
            result["content"] = content.strip() if content else None

            # Extract interaction data
            likes_text = await self.extract_text(self.SELECTORS["likes"])
            result["likes"] = self._parse_count(likes_text)

            collects_text = await self.extract_text(self.SELECTORS["collects"])
            result["collects"] = self._parse_count(collects_text)

            comments_text = await self.extract_text(self.SELECTORS["comments"])
            result["comments"] = self._parse_count(comments_text)

            # Extract publish time
            publish_time = await self.extract_text(self.SELECTORS["publish_time"])
            result["publish_time"] = publish_time.strip() if publish_time else None

            # Count images
            page = await self._ensure_browser()
            images = await page.query_selector_all(self.SELECTORS["images"])
            result["image_count"] = len(images)

            # Extract author info
            author_name = await self.extract_text(self.SELECTORS["author_name"])
            result["author_name"] = author_name.strip() if author_name else None

            author_link = await self.extract_attribute(self.SELECTORS["author_link"], "href")
            result["author_link"] = author_link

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
