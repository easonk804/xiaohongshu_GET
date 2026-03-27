"""LLM API client with multi-provider support."""

import asyncio
import json
import logging
from abc import ABC, abstractmethod
from typing import Any, Optional

from openai import AsyncOpenAI
from dashscope import Generation
from zhipuai import ZhipuAI

from src.config.settings import settings

logger = logging.getLogger(__name__)


class LLMProviderError(Exception):
    """Exception raised when LLM provider fails."""
    pass


class BaseLLMClient(ABC):
    """Abstract base class for LLM clients."""

    @abstractmethod
    async def chat(
        self,
        messages: list[dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 1024,
    ) -> str:
        """Send chat messages and get response."""
        pass

    @abstractmethod
    async def is_available(self) -> bool:
        """Check if the provider is available."""
        pass


class TongyiClient(BaseLLMClient):
    """Tongyi (通义千问) LLM client."""

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or settings.dashscope_api_key
        self.model = "qwen-turbo"  # 快速版本，适合意图识别

    async def chat(
        self,
        messages: list[dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 1024,
    ) -> str:
        """Send chat request to Tongyi."""
        if not self.api_key:
            raise LLMProviderError("Tongyi API key not configured")

        try:
            # DashScope 同步 API 包装为异步
            response = await asyncio.to_thread(
                Generation.call,
                api_key=self.api_key,
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                result_format="message",
            )

            if response.status_code != 200:
                raise LLMProviderError(
                    f"Tongyi API error: {response.code} - {response.message}"
                )
            return response.output.choices[0].message.content
        except Exception as e:
            logger.error(f"Tongyi API call failed: {e}")
            raise LLMProviderError(f"Tongyi API call failed: {e}") from e

    async def is_available(self) -> bool:
        """Check if Tongyi API key is configured."""
        return bool(self.api_key)


class GLMClient(BaseLLMClient):
    """Zhipu GLM LLM client."""

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or settings.zhipu_api_key
        self.model = "glm-4-flash"  # 快速版本
        self._client: Optional[ZhipuAI] = None

    def _get_client(self) -> ZhipuAI:
        if self._client is None:
            self._client = ZhipuAI(api_key=self.api_key)
        return self._client

    async def chat(
        self,
        messages: list[dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 1024,
    ) -> str:
        """Send chat request to GLM."""
        if not self.api_key:
            raise LLMProviderError("GLM API key not configured")

        try:
            client = self._get_client()
            # GLM SDK 是同步的，包装为异步
            response = await asyncio.to_thread(
                client.chat.completions.create,
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"GLM API call failed: {e}")
            raise LLMProviderError(f"GLM API call failed: {e}") from e

    async def is_available(self) -> bool:
        """Check if GLM API key is configured."""
        return bool(self.api_key)


class DeepSeekClient(BaseLLMClient):
    """DeepSeek LLM client (OpenAI compatible)."""

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or settings.deepseek_api_key
        self.model = "deepseek-chat"
        self._client: Optional[AsyncOpenAI] = None

    def _get_client(self) -> AsyncOpenAI:
        if self._client is None:
            self._client = AsyncOpenAI(
                api_key=self.api_key,
                base_url="https://api.deepseek.com/v1",
            )
        return self._client

    async def chat(
        self,
        messages: list[dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 1024,
    ) -> str:
        """Send chat request to DeepSeek."""
        if not self.api_key:
            raise LLMProviderError("DeepSeek API key not configured")

        try:
            client = self._get_client()
            response = await client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"DeepSeek API call failed: {e}")
            raise LLMProviderError(f"DeepSeek API call failed: {e}") from e

    async def is_available(self) -> bool:
        """Check if DeepSeek API key is configured."""
        return bool(self.api_key)


class LLMClient:
    """Unified LLM client with provider fallback."""

    PROVIDERS = {
        "tongyi": TongyiClient,
        "glm": GLMClient,
        "deepseek": DeepSeekClient,
    }

    # Provider fallback order
    FALLBACK_ORDER = ["tongyi", "glm", "deepseek"]

    def __init__(self, provider: Optional[str] = None):
        self._preferred_provider = provider or settings.llm_provider
        self._clients: dict[str, BaseLLMClient] = {}
        self._init_clients()

    def _init_clients(self) -> None:
        """Initialize all available LLM clients."""
        self._clients["tongyi"] = TongyiClient()
        self._clients["glm"] = GLMClient()
        self._clients["deepseek"] = DeepSeekClient()

    def _get_provider_order(self) -> list[str]:
        """Get provider order with preferred provider first."""
        order = [self._preferred_provider]
        for provider in self.FALLBACK_ORDER:
            if provider not in order:
                order.append(provider)
        return order

    async def chat(
        self,
        messages: list[dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 1024,
    ) -> tuple[str, str]:
        """Send chat request with fallback to other providers.

        Returns:
            Tuple of (response_content, provider_name)
        """
        errors = []

        for provider in self._get_provider_order():
            client = self._clients.get(provider)
            if client is None:
                continue

            try:
                if not await client.is_available():
                    logger.debug(f"Provider {provider} not available, skipping")
                    continue

                logger.info(f"Trying LLM provider: {provider}")
                response = await client.chat(
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                )
                logger.info(f"LLM call successful with provider: {provider}")
                return response, provider
            except LLMProviderError as e:
                errors.append(f"{provider}: {e}")
                logger.warning(f"Provider {provider} failed: {e}")
                continue

        # All providers failed
        error_msg = f"All LLM providers failed: {'; '.join(errors)}"
        logger.error(error_msg)
        raise LLMProviderError(error_msg)

    async def chat_json(
        self,
        messages: list[dict[str, str]],
        temperature: float = 0.3,  # Lower temperature for structured output
        max_tokens: int = 1024,
    ) -> tuple[dict[str, Any], str]:
        """Send chat request expecting JSON response.

        Returns:
            Tuple of (parsed_json, provider_name)
        """
        response, provider = await self.chat(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        # Try to parse JSON from response
        try:
            # Handle potential markdown code blocks
            content = response.strip()
            if content.startswith("```"):
                # Extract JSON from code block
                lines = content.split("\n")
                content = "\n".join(lines[1:-1])

            return json.loads(content), provider
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON response: {e}\nResponse: {response}")
            raise LLMProviderError(
                f"Failed to parse JSON response: {e}"
            ) from e

    async def health_check(self) -> dict[str, bool]:
        """Check availability of all providers."""
        results = {}
        for provider, client in self._clients.items():
            try:
                results[provider] = await client.is_available()
            except Exception:
                results[provider] = False
        return results


# Global client instance
_client: Optional[LLMClient] = None


def get_llm_client() -> LLMClient:
    """Get or create global LLM client instance."""
    global _client
    if _client is None:
        _client = LLMClient()
    return _client
