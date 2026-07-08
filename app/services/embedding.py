"""
Embedding service — generates text embeddings via OpenAI-compatible API.
"""
from openai import AsyncOpenAI

from app.config import settings


class EmbeddingService:
    """Generates embeddings for knowledge entries and user queries."""

    def __init__(self):
        self._client: AsyncOpenAI | None = None

    @property
    def is_configured(self) -> bool:
        return bool(settings.embedding_api_base and settings.embedding_api_key)

    @property
    def client(self) -> AsyncOpenAI:
        if self._client is None:
            self._client = AsyncOpenAI(
                base_url=settings.embedding_api_base,
                api_key=settings.embedding_api_key,
            )
        return self._client

    async def embed(self, text: str) -> list[float]:
        """Generate embedding vector for a text."""
        if not self.is_configured:
            raise RuntimeError("Embedding API not configured")
        response = await self.client.embeddings.create(
            model=settings.embedding_model,
            input=text,
        )
        return response.data[0].embedding

    @staticmethod
    def encode_vector(vec: list[float]) -> str:
        """Encode embedding vector as comma-separated string for DB storage."""
        return ",".join(str(v) for v in vec)

    @staticmethod
    def decode_vector(encoded: str) -> list[float]:
        """Decode comma-separated string back to list of floats."""
        return [float(x) for x in encoded.split(",")]
