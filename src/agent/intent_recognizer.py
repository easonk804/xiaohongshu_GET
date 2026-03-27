"""Intent recognizer using LLM."""

import logging
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field, field_validator

from src.llm.client import LLMClient, LLMProviderError, get_llm_client

logger = logging.getLogger(__name__)


class IntentType(str, Enum):
    """Intent types for user requests."""

    BROWSE_POST = "browse_post"
    BROWSE_ACCOUNT = "browse_account"
    SEARCH = "search"
    ANALYZE_BLOGGER = "analyze_blogger"
    INVALID = "invalid"


class IntentParams(BaseModel):
    """Parameters extracted from user input."""

    url: Optional[str] = Field(None, description="URL for browse intents")
    keyword: Optional[str] = Field(None, description="Keyword for search intent")

    @field_validator("url")
    @classmethod
    def validate_url(cls, v: Optional[str]) -> Optional[str]:
        """Validate URL is a valid Xiaohongshu URL."""
        if v is None:
            return v
        valid_domains = [
            "xhslink.com",
            "xiaohongshu.com",
            "www.xiaohongshu.com",
        ]
        if not any(domain in v for domain in valid_domains):
            raise ValueError("URL must be a valid Xiaohongshu URL")
        return v


class IntentResult(BaseModel):
    """Result of intent recognition."""

    intent: IntentType = Field(IntentType.INVALID, description="Recognized intent type")
    params: IntentParams = Field(default_factory=IntentParams, description="Extracted parameters")
    provider: Optional[str] = Field(None, description="LLM provider used")
    error: Optional[str] = Field(None, description="Error message if recognition failed")

    model_config = {"use_enum_values": True}


# System prompt for intent recognition
INTENT_PROMPT = """你是一个意图识别助手。分析用户的输入，识别意图类型并提取参数。

意图类型：
- browse_post: 浏览帖子详情（用户提供帖子链接）
- browse_account: 浏览账号主页（用户提供账号主页链接）
- search: 简单搜索帖子（用户只想搜索内容）
- analyze_blogger: 分析博主（用户想找优质博主、分析流量、筛选高流量博主）
- invalid: 完全无法理解的意图

重要规则：
1. 如果用户提到"筛选博主"、"找优质博主"、"分析流量"、"为什么流量好"、"点赞收藏评论"等，是 analyze_blogger
2. 如果用户只是简单搜索内容，是 search
3. 只有明确提供了小红书链接时才是 browse_post 或 browse_account

返回 JSON 格式：
{
    "intent": "意图类型",
    "params": {
        "url": "链接地址（browse_post/browse_account 时填写，否则 null）",
        "keyword": "搜索关键词（search/analyze_blogger 时填写用户想找的内容，否则 null）"
    }
}

示例：
输入："帮我看看这个帖子：https://xhslink.com/abc"
输出：{"intent": "browse_post", "params": {"url": "https://xhslink.com/abc", "keyword": null}}

输入："搜索美妆教程"
输出：{"intent": "search", "params": {"url": null, "keyword": "美妆教程"}}

输入："帮我找教学物理的博主"
输出：{"intent": "search", "params": {"url": null, "keyword": "教学物理的博主"}}

输入："筛选出物理教学领域流量好的博主，分析为什么流量好"
输出：{"intent": "analyze_blogger", "params": {"url": null, "keyword": "物理教学"}}

输入："找出美妆博主中点赞收藏评论高的，分析原因"
输出：{"intent": "analyze_blogger", "params": {"url": null, "keyword": "美妆博主"}}

输入："看看这个博主：https://www.xiaohongshu.com/user/profile/abc"
输出：{"intent": "browse_account", "params": {"url": "https://www.xiaohongshu.com/user/profile/abc", "keyword": null}}

输入："今天天气怎么样"
输出：{"intent": "invalid", "params": {"url": null, "keyword": null}}

只返回 JSON，不要其他文字。"""


class IntentRecognizer:
    """Recognizes user intent from natural language input using LLM."""

    def __init__(self, llm_client: Optional[LLMClient] = None):
        self.llm_client = llm_client or get_llm_client()

    async def recognize(self, user_input: str) -> IntentResult:
        """Recognize intent from user input.

        Args:
            user_input: Natural language input from user

        Returns:
            IntentResult with intent type, parameters, and metadata
        """
        messages = [
            {"role": "system", "content": INTENT_PROMPT},
            {"role": "user", "content": user_input},
        ]

        try:
            result, provider = await self.llm_client.chat_json(
                messages=messages,
                temperature=0.3,  # Lower temperature for consistent output
                max_tokens=256,
            )

            # Parse and validate result
            intent_type = result.get("intent", "invalid")
            params_data = result.get("params", {})

            # Validate intent type
            try:
                intent = IntentType(intent_type)
            except ValueError:
                intent = IntentType.INVALID

            # Build params with validation
            try:
                params = IntentParams(**params_data)
            except Exception as e:
                logger.warning(f"Invalid params: {e}")
                params = IntentParams()

            # Validate URL for browse intents
            if intent in (IntentType.BROWSE_POST, IntentType.BROWSE_ACCOUNT):
                if not params.url:
                    return IntentResult(
                        intent=IntentType.INVALID,
                        params=params,
                        provider=provider,
                        error="请提供有效的小红书链接",
                    )

            return IntentResult(
                intent=intent,
                params=params,
                provider=provider,
            )

        except LLMProviderError as e:
            logger.error(f"LLM provider error: {e}")
            return IntentResult(
                intent=IntentType.INVALID,
                error=f"意图识别服务暂时不可用，请稍后重试",
            )
        except Exception as e:
            logger.error(f"Intent recognition failed: {e}")
            return IntentResult(
                intent=IntentType.INVALID,
                error="无法识别您的意图，请尝试更明确的表达",
            )

    async def health_check(self) -> dict[str, bool]:
        """Check LLM provider availability."""
        return await self.llm_client.health_check()
