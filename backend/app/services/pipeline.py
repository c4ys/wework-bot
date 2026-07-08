"""消息管道 —— FaqPipeline + Router。

处理客户消息的核心业务逻辑。
"""

from __future__ import annotations

from dataclasses import dataclass, field

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models import KnowledgeEntry, Message, Session
from app.services.knowledge import KnowledgeService


@dataclass
class PipelineResult:
    """管道处理结果。"""

    action: str  # "faq_reply" | "transfer" | "no_match"
    reply_content: str | None = None
    matched_entry: KnowledgeEntry | None = None
    confidence: float | None = None


class FaqPipeline:
    """FAQ 管道 —— 向量检索 + 直接返回知识条目原文。"""

    def __init__(self, db: AsyncSession):
        self.knowledge = KnowledgeService(db)

    async def process(self, query_text: str) -> PipelineResult:
        """处理一条 FAQ 查询。"""
        results = await self.knowledge.vector_search(
            query_text,
            top_k=settings.vector_top_k,
            threshold=settings.vector_match_threshold,
        )

        if results:
            best_entry, confidence = results[0]
            await self.knowledge.increment_hit(best_entry.id)
            return PipelineResult(
                action="faq_reply",
                reply_content=best_entry.content,
                matched_entry=best_entry,
                confidence=confidence,
            )

        return PipelineResult(action="no_match")


class Router:
    """消息路由器 —— 决定消息走 FaqPipeline 还是 ToolPipeline。

    MVP: ToolPipeline 未实现时，未命中 FAQ 则走转人工判定。
    后续扩展：检查是否有可用 MCP Tool + LLM 配置，决定是否走 ToolPipeline。
    """

    def __init__(self, db: AsyncSession):
        self.db = db
        self.faq = FaqPipeline(db)

    async def route(self, *, session_id: int, query_text: str, msgid: str) -> PipelineResult:
        """路由一条客户消息。"""
        # Step 1: 走 FaqPipeline
        result = await self.faq.process(query_text)

        # Step 2: FAQ 命中 → 直接返回
        if result.action == "faq_reply":
            return result

        # Step 3: 未命中 → 尝试 ToolPipeline（若有 LLM + MCP）
        if settings.llm_configured:
            # TODO: ToolPipeline 实现（后续迭代）
            pass

        # Step 4: 都无法处理 → 转人工
        return PipelineResult(action="transfer")
