"""Account browser for extracting user profile and notes list."""

import re
from typing import Any, Optional

from .base_browser import BaseBrowser


class AccountBrowser(BaseBrowser):
    """Browser executor for account profile extraction."""

    # CSS selectors for Xiaohongshu user page
    SELECTORS = {
        "nickname": ".user-name, [class*='user-name'], .user-info .name",
        "description": ".user-desc, [class*='user-desc'], .user-info .desc",
        "fans_count": ".fans .count, [class*='fans'] .count, .user-interactions .fans",
        "follow_count": ".follow .count, [class*='follow'] .count, .user-interactions .follow",
        "liked_count": ".liked .count, [class*='liked'] .count, .user-interactions .liked",
        "note_item": ".note-item, [class*='note-item'], .feeds-item",
        "note_title": ".title, [class*='title']",
        "note_link": "a",
        "note_likes": ".like .count, [class*='like'] .count",
    }

    async def execute(self, url: str, max_notes: int = 10) -> dict[str, Any]:
        """Extract account profile and notes list from URL.

        Args:
            url: Xiaohongshu user profile URL
            max_notes: Maximum number of notes to extract (default 10)

        Returns:
            Dict with account info: nickname, description, fans_count,
            follow_count, liked_count, notes list, source_url
        """
        result = {
            "nickname": None,
            "description": None,
            "fans_count": 0,
            "follow_count": 0,
            "liked_count": 0,
            "notes": [],
            "source_url": url,
            "success": False,
            "error": None,
        }

        try:
            # Navigate to the user page
            await self.navigate(url)

            # Wait for user info to load
            await self.wait_for_selector(".user-info, [class*='user-info'], .user-name", timeout=15000)

            # Extract nickname
            nickname = await self.extract_text(self.SELECTORS["nickname"])
            result["nickname"] = nickname.strip() if nickname else None

            # Extract description
            description = await self.extract_text(self.SELECTORS["description"])
            result["description"] = description.strip() if description else None

            # Extract counts
            fans_text = await self.extract_text(self.SELECTORS["fans_count"])
            result["fans_count"] = self._parse_count(fans_text)

            follow_text = await self.extract_text(self.SELECTORS["follow_count"])
            result["follow_count"] = self._parse_count(follow_text)

            liked_text = await self.extract_text(self.SELECTORS["liked_count"])
            result["liked_count"] = self._parse_count(liked_text)

            # Extract notes list
            page = await self._ensure_browser()
            note_items = await page.query_selector_all(self.SELECTORS["note_item"])

            notes = []
            for i, item in enumerate(note_items[:max_notes]):
                try:
                    title_elem = await item.query_selector(self.SELECTORS["note_title"])
                    title = await title_elem.text_content() if title_elem else None

                    link_elem = await item.query_selector(self.SELECTORS["note_link"])
                    link = await link_elem.get_attribute("href") if link_elem else None

                    likes_elem = await item.query_selector(self.SELECTORS["note_likes"])
                    likes_text = await likes_elem.text_content() if likes_elem else None
                    likes = self._parse_count(likes_text)

                    if title:
                        notes.append({
                            "title": title.strip(),
                            "link": link,
                            "likes": likes,
                        })
                except Exception:
                    continue

            result["notes"] = notes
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
