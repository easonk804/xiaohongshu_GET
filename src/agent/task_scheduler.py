"""Task scheduler for managing browser execution."""

from enum import Enum
from typing import Any, Callable

from src.browser.account_browser import AccountBrowser
from src.browser.post_browser import PostBrowser
from src.browser.search_browser import SearchBrowser
from src.browser.blogger_analyzer import BloggerAnalyzer


class TaskStatus(str, Enum):
    """Task execution status."""

    IDLE = "idle"
    INTENT_RECOGNIZING = "intent_recognizing"
    EXECUTING = "executing"
    EXTRACTING = "extracting"
    COMPLETED = "completed"
    FAILED = "failed"


class TaskScheduler:
    """Schedules and executes browser tasks based on intent."""

    def __init__(self):
        self.status = TaskStatus.IDLE
        self._status_callback: Callable[[TaskStatus, str], None] | None = None
        self._post_browser: PostBrowser | None = None
        self._account_browser: AccountBrowser | None = None
        self._search_browser: SearchBrowser | None = None
        self._blogger_analyzer: BloggerAnalyzer | None = None

    def set_status_callback(
        self, callback: Callable[[TaskStatus, str], None]
    ) -> None:
        """Set callback for status updates."""
        self._status_callback = callback

    async def _update_status(self, status: TaskStatus, message: str = "") -> None:
        """Update status and notify callback."""
        self.status = status
        if self._status_callback:
            self._status_callback(status, message)

    async def execute(self, intent: str, params: dict[str, Any]) -> dict[str, Any]:
        """Execute task based on intent.

        Args:
            intent: Intent type from recognizer
            params: Parameters extracted from user input

        Returns:
            Execution result dict with success status and data
        """
        try:
            if intent == "browse_post":
                return await self._execute_browse_post(params)
            elif intent == "browse_account":
                return await self._execute_browse_account(params)
            elif intent == "search":
                return await self._execute_search(params)
            elif intent == "analyze_blogger":
                return await self._execute_analyze_blogger(params)
            else:
                return {
                    "success": False,
                    "error": "无法识别的意图，请尝试以下格式：\n"
                    "- 帮我看看这个帖子：[链接]\n"
                    "- 搜索 [关键词]\n"
                    "- 看看这个博主：[链接]",
                }
        except Exception as e:
            await self._update_status(TaskStatus.FAILED, f"执行失败: {str(e)}")
            return {"success": False, "error": str(e)}

    async def _execute_browse_post(self, params: dict[str, Any]) -> dict[str, Any]:
        """Execute browse post task."""
        url = params.get("url")
        if not url:
            return {"success": False, "error": "缺少帖子链接"}

        await self._update_status(TaskStatus.EXECUTING, "正在访问页面...")
        if self._post_browser is None:
            self._post_browser = PostBrowser()

        await self._update_status(TaskStatus.EXTRACTING, "正在提取信息...")
        result = await self._post_browser.execute(url)
        await self._update_status(TaskStatus.COMPLETED, "完成")
        return result

    async def _execute_browse_account(
        self, params: dict[str, Any]
    ) -> dict[str, Any]:
        """Execute browse account task."""
        url = params.get("url")
        if not url:
            return {"success": False, "error": "缺少账号链接"}

        await self._update_status(TaskStatus.EXECUTING, "正在访问主页...")
        if self._account_browser is None:
            self._account_browser = AccountBrowser()

        await self._update_status(TaskStatus.EXTRACTING, "正在提取信息...")
        result = await self._account_browser.execute(url)
        await self._update_status(TaskStatus.COMPLETED, "完成")
        return result

    async def _execute_search(self, params: dict[str, Any]) -> dict[str, Any]:
        """Execute search task."""
        keyword = params.get("keyword")
        if not keyword:
            return {"success": False, "error": "缺少搜索关键词"}

        await self._update_status(TaskStatus.EXECUTING, f"正在搜索: {keyword}...")
        if self._search_browser is None:
            self._search_browser = SearchBrowser()

        await self._update_status(TaskStatus.EXTRACTING, "正在提取结果...")
        result = await self._search_browser.execute(keyword)
        await self._update_status(TaskStatus.COMPLETED, "完成")
        return result

    async def _execute_analyze_blogger(self, params: dict[str, Any]) -> dict[str, Any]:
        """Execute blogger analysis task."""
        keyword = params.get("keyword")
        if not keyword:
            return {"success": False, "error": "缺少搜索关键词"}

        await self._update_status(TaskStatus.EXECUTING, f"正在分析 [{keyword}] 领域的优质博主...")
        if self._blogger_analyzer is None:
            self._blogger_analyzer = BloggerAnalyzer()

        await self._update_status(TaskStatus.EXTRACTING, "正在筛选高流量博主...")
        result = await self._blogger_analyzer.execute(keyword, top_n=5, min_likes=500)
        await self._update_status(TaskStatus.COMPLETED, "完成")
        return result

    async def close(self) -> None:
        """Close all browser resources."""
        if self._post_browser:
            await self._post_browser.close()
        if self._account_browser:
            await self._account_browser.close()
        if self._search_browser:
            await self._search_browser.close()
        if self._blogger_analyzer:
            await self._blogger_analyzer.close()
