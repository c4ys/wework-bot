"""
Application configuration, loaded from environment variables.
"""
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings."""

    # -- App --
    app_name: str = "wework-bot"
    debug: bool = False
    secret_key: str = "change-me-in-production"

    # -- Postgres (for Piccolo) --
    postgres_db: str = "wework_bot"
    postgres_user: str = "wework_bot"
    postgres_password: str = "wework_bot"
    postgres_host: str = "localhost"
    postgres_port: int = 5432

    # -- Redis --
    redis_url: str = "redis://localhost:6379/0"
    wecom_queue_key: str = "wecom:callback:queue"

    # -- WeCom / 企业微信 --
    wecom_corp_id: str = ""
    wecom_secret: str = ""
    wecom_token: str = ""  # callback verification token
    wecom_encoding_aes_key: str = ""  # callback message encryption key

    # -- AI / Embedding --
    embedding_api_base: str = ""  # e.g. https://api.openai.com/v1
    embedding_api_key: str = ""
    embedding_model: str = "text-embedding-3-small"

    # -- AI / LLM (optional — system works without it for FAQ-only mode) --
    llm_api_base: str = ""
    llm_api_key: str = ""
    llm_model: str = "gpt-4o"

    # -- Matching --
    match_confidence_threshold: float = 0.75  # below → try LLM or transfer

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
