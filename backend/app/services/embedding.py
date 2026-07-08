"""Embedding 服务 —— 调用 OpenAI 兼容 API 生成文本向量。"""

from __future__ import annotations

import asyncio
from typing import Sequence

from openai import AsyncOpenAI

from app.config import settings


class EmbeddingService:
    """文本向量化服务。

    若未配置 embedding API，则服务不可用。
    """

    def __init__(self) -> None:
        self._client: AsyncOpenAI | None = None

    @property
    def available(self) -> bool:
        return settings.embedding_configured

    async def _ensure_client(self) -> AsyncOpenAI:
        if self._client is None:
            self._client = AsyncOpenAI(
                base_url=settings.embedding_api_base,
                api_key=settings.embedding_api_key.get_secret_value() if settings.embedding_api_key else "none",
            )
        return self._client

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """对多个文本批量生成 embedding。"""
        client = await self._ensure_client()
        resp = await client.embeddings.create(
            model=settings.embedding_model,
            input=texts,
        )
        return [d.embedding for d in resp.data]

    async def embed_text(self, text: str) -> list[float]:
        """对单个文本生成 embedding。"""
        results = await self.embed_texts([text])
        return results[0]

    async def embed_batch(self, texts: list[str], batch_size: int = 20) -> list[list[float]]:
        """分批生成 embedding，避免单次请求过大。"""
        results: list[list[float]] = []
        for i in range(0, len(texts), batch_size):
            batch = texts[i : i + batch_size]
            results.extend(await self.embed_texts(batch))
        return results


# 全局单例
embedding_service = EmbeddingService()
