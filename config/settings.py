"""Configuration settings for XHS Agent."""

import os
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # LLM Provider Configuration
    llm_provider: Literal["tongyi", "glm", "deepseek"] = "tongyi"
    
    # LLM API Keys
    dashscope_api_key: str = ""  # 通义千问
    zhipu_api_key: str = ""  # 智谱 GLM
    deepseek_api_key: str = ""  # DeepSeek

    # Browser Configuration
    browser_headless: bool = True
    browser_timeout: int = 30000  # milliseconds
    chrome_user_data_dir: str = str(
        Path.home() / ".xhs_agent" / "chrome_profile"
    )

    # Server Configuration
    server_host: str = "0.0.0.0"
    server_port: int = 8000

    # Task Configuration
    max_posts_per_task: int = 10  # MVP 风控限制
    request_delay_min: float = 1.0  # seconds
    request_delay_max: float = 3.0  # seconds

    # Retry Configuration
    max_retries: int = 2
    retry_delay: float = 2.0  # seconds

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "extra": "ignore",
    }


# Global settings instance
settings = Settings()
