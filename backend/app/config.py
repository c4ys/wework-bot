"""wework-bot 配置管理。

所有配置通过环境变量或 .env 文件读取，使用 pydantic-settings。
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="WWBOT_",
        case_sensitive=False,
    )

    # ── 基础 ──
    debug: bool = False
    log_level: Literal["TRACE", "DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"

    # ── 数据库 ──
    database_url: str = "postgresql+asyncpg://weworkbot:weworkbot@localhost:5432/weworkbot"

    # ── Redis ──
    redis_url: str = "redis://localhost:6379/0"

    # ── Embedding API ──
    embedding_api_base: str = "https://api.openai.com/v1"
    embedding_api_key: SecretStr | None = None
    embedding_model: str = "text-embedding-3-small"

    # ── LLM API（可选） ──
    llm_api_base: str = "https://api.openai.com/v1"
    llm_api_key: SecretStr | None = None
    llm_model: str = "gpt-4o-mini"

    # ── 向量检索 ──
    vector_match_threshold: float = 0.75
    vector_top_k: int = 5

    # ── 企微回调 ──
    wework_corp_id: str = ""
    wework_token: str = ""           # 回调验证 token
    wework_encoding_aes_key: str = "" # 回调加解密 key

    # ── 企微 API ──
    wework_api_secret: SecretStr | None = None  # 应用的 secret，用于获取 access_token

    # ── 管理后台 ──
    admin_secret_key: SecretStr = SecretStr("change-me-in-production")
    admin_token_expire_minutes: int = 480  # 8 hours
    admin_default_username: str = "admin"
    admin_default_password: SecretStr = SecretStr("admin123")

    # ── 消息队列 ──
    msg_queue_name: str = "wework:msg_queue"
    msg_queue_block_ms: int = 5000

    # ── MCP ──
    mcp_tool_call_timeout: int = 30  # seconds

    @model_validator(mode="after")
    def _validate_llm_optional(self) -> "Settings":
        """LLM 是可选的——仅当 api_key 存在时才认为已配置。"""
        return self

    @property
    def llm_configured(self) -> bool:
        return self.llm_api_key is not None

    @property
    def embedding_configured(self) -> bool:
        return self.embedding_api_key is not None


settings = Settings()
