"""配置管理模块"""
from pydantic_settings import BaseSettings
from typing import Optional
from enum import Enum


class LLMProvider(str, Enum):
    TONGYI = "tongyi"
    GLM = "glm"
    DEEPSEEK = "deepseek"


class Settings(BaseSettings):
    """应用配置"""
    
    # 服务配置
    app_name: str = "小红书智能浏览 Agent"
    app_version: str = "0.1.0"
    debug: bool = True
    host: str = "0.0.0.0"
    port: int = 8000
    
    # LLM 配置
    llm_provider: LLMProvider = LLMProvider.TONGYI
    dashscope_api_key: Optional[str] = None  # 通义千问
    zhipu_api_key: Optional[str] = None  # 智谱 GLM
    deepseek_api_key: Optional[str] = None
    deepseek_base_url: str = "https://api.deepseek.com"
    
    # 浏览器配置
    chrome_user_data_dir: Optional[str] = None
    headless: bool = False
    page_timeout: int = 30000  # 毫秒
    
    # 风控配置
    max_posts_per_task: int = 10
    request_delay_min: float = 1.0
    request_delay_max: float = 3.0
    
    # 重试配置
    max_retries: int = 2
    retry_delay: float = 2.0  # 秒
    
    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "extra": "ignore",  # 忽略未定义的环境变量
    }


settings = Settings()
