"""Tests for intent recognizer module."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from src.agent.intent_recognizer import (
    IntentRecognizer,
    IntentType,
    IntentParams,
    IntentResult,
)
from src.llm.client import LLMProviderError


class TestIntentParams:
    """Tests for IntentParams validation."""

    def test_valid_url_xhslink(self):
        """Test valid xhslink.com URL."""
        params = IntentParams(url="https://xhslink.com/abc123")
        assert params.url == "https://xhslink.com/abc123"

    def test_valid_url_xiaohongshu(self):
        """Test valid xiaohongshu.com URL."""
        params = IntentParams(url="https://www.xiaohongshu.com/explore/abc123")
        assert params.url == "https://www.xiaohongshu.com/explore/abc123"

    def test_valid_url_user_profile(self):
        """Test valid user profile URL."""
        params = IntentParams(url="https://www.xiaohongshu.com/user/profile/abc123")
        assert params.url == "https://www.xiaohongshu.com/user/profile/abc123"

    def test_invalid_url_other_domain(self):
        """Test invalid URL from other domain."""
        with pytest.raises(ValueError, match="URL must be a valid Xiaohongshu URL"):
            IntentParams(url="https://google.com/abc")

    def test_none_url_is_valid(self):
        """Test None URL is valid (for search intent)."""
        params = IntentParams(url=None, keyword="test")
        assert params.url is None

    def test_keyword_param(self):
        """Test keyword parameter."""
        params = IntentParams(keyword="美妆教程")
        assert params.keyword == "美妆教程"


class TestIntentResult:
    """Tests for IntentResult model."""

    def test_default_values(self):
        """Test default values."""
        result = IntentResult()
        assert result.intent == IntentType.INVALID
        assert result.params == IntentParams()
        assert result.provider is None
        assert result.error is None

    def test_with_all_fields(self):
        """Test with all fields populated."""
        params = IntentParams(url="https://xhslink.com/abc")
        result = IntentResult(
            intent=IntentType.BROWSE_POST,
            params=params,
            provider="tongyi",
        )
        assert result.intent == IntentType.BROWSE_POST
        assert result.params.url == "https://xhslink.com/abc"
        assert result.provider == "tongyi"


class TestIntentRecognizer:
    """Tests for IntentRecognizer class."""

    @pytest.fixture
    def mock_llm_client(self):
        """Create mock LLM client."""
        client = MagicMock()
        client.chat_json = AsyncMock()
        client.health_check = AsyncMock(return_value={"tongyi": True, "glm": True, "deepseek": False})
        return client

    @pytest.fixture
    def recognizer(self, mock_llm_client):
        """Create recognizer with mock client."""
        return IntentRecognizer(llm_client=mock_llm_client)

    @pytest.mark.asyncio
    async def test_recognize_browse_post(self, recognizer, mock_llm_client):
        """Test [T1.1] browse_post intent recognition."""
        mock_llm_client.chat_json.return_value = (
            {
                "intent": "browse_post",
                "params": {"url": "https://xhslink.com/abc", "keyword": None},
            },
            "tongyi",
        )

        result = await recognizer.recognize("帮我看看这个帖子：https://xhslink.com/abc")

        assert result.intent == IntentType.BROWSE_POST
        assert result.params.url == "https://xhslink.com/abc"
        assert result.provider == "tongyi"
        assert result.error is None

    @pytest.mark.asyncio
    async def test_recognize_search(self, recognizer, mock_llm_client):
        """Test [T1.2] search intent recognition."""
        mock_llm_client.chat_json.return_value = (
            {
                "intent": "search",
                "params": {"url": None, "keyword": "美妆 教程"},
            },
            "tongyi",
        )

        result = await recognizer.recognize("搜索 美妆 教程")

        assert result.intent == IntentType.SEARCH
        assert result.params.keyword == "美妆 教程"
        assert result.provider == "tongyi"

    @pytest.mark.asyncio
    async def test_recognize_browse_account(self, recognizer, mock_llm_client):
        """Test [T1.3] browse_account intent recognition."""
        mock_llm_client.chat_json.return_value = (
            {
                "intent": "browse_account",
                "params": {
                    "url": "https://www.xiaohongshu.com/user/profile/abc",
                    "keyword": None,
                },
            },
            "glm",
        )

        result = await recognizer.recognize(
            "看看这个博主：https://www.xiaohongshu.com/user/profile/abc"
        )

        assert result.intent == IntentType.BROWSE_ACCOUNT
        assert result.params.url == "https://www.xiaohongshu.com/user/profile/abc"
        assert result.provider == "glm"

    @pytest.mark.asyncio
    async def test_recognize_invalid_intent(self, recognizer, mock_llm_client):
        """Test [T1.4] invalid intent recognition."""
        mock_llm_client.chat_json.return_value = (
            {"intent": "invalid", "params": {"url": None, "keyword": None}},
            "tongyi",
        )

        result = await recognizer.recognize("随便看看")

        assert result.intent == IntentType.INVALID
        assert result.error is None

    @pytest.mark.asyncio
    async def test_recognize_browse_post_without_url(self, recognizer, mock_llm_client):
        """Test browse_post intent without URL returns invalid."""
        mock_llm_client.chat_json.return_value = (
            {"intent": "browse_post", "params": {"url": None, "keyword": None}},
            "tongyi",
        )

        result = await recognizer.recognize("帮我看看帖子")

        assert result.intent == IntentType.INVALID
        assert "请提供有效的小红书链接" in result.error

    @pytest.mark.asyncio
    async def test_recognize_llm_provider_error(self, recognizer, mock_llm_client):
        """Test handling of LLM provider error."""
        mock_llm_client.chat_json.side_effect = LLMProviderError("All providers failed")

        result = await recognizer.recognize("测试输入")

        assert result.intent == IntentType.INVALID
        assert "意图识别服务暂时不可用" in result.error

    @pytest.mark.asyncio
    async def test_recognize_invalid_intent_type_from_llm(self, recognizer, mock_llm_client):
        """Test handling of invalid intent type from LLM response."""
        mock_llm_client.chat_json.return_value = (
            {"intent": "unknown_intent", "params": {"url": None, "keyword": None}},
            "tongyi",
        )

        result = await recognizer.recognize("测试输入")

        assert result.intent == IntentType.INVALID

    @pytest.mark.asyncio
    async def test_health_check(self, recognizer, mock_llm_client):
        """Test health check returns provider availability."""
        result = await recognizer.health_check()

        assert result["tongyi"] is True
        assert result["glm"] is True
        assert result["deepseek"] is False


class TestIntentRecognizerIntegration:
    """Integration tests requiring actual LLM API (skip by default)."""

    @pytest.fixture
    def real_recognizer(self):
        """Create recognizer with real LLM client."""
        # Skip if no API key configured
        pytest.skip("Integration test - requires API key")

    @pytest.mark.asyncio
    @pytest.mark.skip(reason="Integration test - requires API key")
    async def test_real_browse_post_recognition(self, real_recognizer):
        """Test real browse_post recognition with actual LLM."""
        result = await real_recognizer.recognize(
            "帮我看看这个帖子：https://xhslink.com/test"
        )
        assert result.intent == IntentType.BROWSE_POST
