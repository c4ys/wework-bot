"""知识库服务 —— CRUD、embedding 生成、向量检索。"""

from __future__ import annotations

from datetime import datetime
from typing import Sequence

from sqlalchemy import select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import KnowledgeEntry, VECTOR_DIM
from app.services.embedding import embedding_service


class KnowledgeService:
    """知识条目管理 + 向量检索。"""

    def __init__(self, db: AsyncSession):
        self.db = db

    # ── CRUD ──

    async def create(self, title: str, content: str) -> KnowledgeEntry:
        entry = KnowledgeEntry(
            title=title,
            content=content,
            status="active",
        )
        self.db.add(entry)
        await self.db.flush()

        # 异步生成 embedding（不阻塞返回）
        if embedding_service.available:
            try:
                embedding = await embedding_service.embed_text(content)
                entry.embedding = embedding
                await self.db.flush()
            except Exception:
                pass  # embedding 生成失败不阻碍创建

        await self.db.commit()
        await self.db.refresh(entry)
        return entry

    async def update(self, entry_id: int, *, title: str | None = None, content: str | None = None, status: str | None = None) -> KnowledgeEntry | None:
        entry = await self.get(entry_id)
        if entry is None:
            return None

        if title is not None:
            entry.title = title
        if content is not None:
            entry.content = content
            # 内容变更 → 重新生成 embedding
            if embedding_service.available:
                try:
                    entry.embedding = await embedding_service.embed_text(content)
                except Exception:
                    pass
        if status is not None:
            entry.status = status
        entry.updated_at = datetime.utcnow()

        await self.db.commit()
        await self.db.refresh(entry)
        return entry

    async def delete(self, entry_id: int) -> bool:
        entry = await self.get(entry_id)
        if entry is None:
            return False
        await self.db.delete(entry)
        await self.db.commit()
        return True

    async def get(self, entry_id: int) -> KnowledgeEntry | None:
        return await self.db.get(KnowledgeEntry, entry_id)

    async def list_all(
        self,
        *,
        status: str | None = "active",
        offset: int = 0,
        limit: int = 50,
    ) -> tuple[list[KnowledgeEntry], int]:
        """列出知识条目，支持分页和状态过滤。"""
        base = select(KnowledgeEntry)
        count_q = select(func_count(KnowledgeEntry.id))

        if status is not None:
            base = base.where(KnowledgeEntry.status == status)
            count_q = count_q.where(KnowledgeEntry.status == status)

        # 总数
        total = (await self.db.execute(count_q)).scalar_one()

        # 数据
        rows = (
            (await self.db.execute(base.order_by(KnowledgeEntry.id.desc()).offset(offset).limit(limit)))
            .scalars()
            .all()
        )
        return list(rows), total

    # ── 向量检索 ──

    async def vector_search(
        self,
        query_text: str,
        *,
        top_k: int = 5,
        threshold: float = 0.75,
    ) -> list[tuple[KnowledgeEntry, float]]:
        """向量语义检索。

        返回 (entry, similarity) 列表，按相似度降序，仅含 >= threshold 的结果。
        """
        if not embedding_service.available:
            return []

        query_vec = await embedding_service.embed_text(query_text)
        vec_str = "[" + ",".join(str(v) for v in query_vec) + "]"

        stmt = text("""
            SELECT id, 1 - (embedding <=> :vec) AS similarity
            FROM knowledge_entries
            WHERE status = 'active'
              AND embedding IS NOT NULL
              AND 1 - (embedding <=> :vec) >= :threshold
            ORDER BY embedding <=> :vec
            LIMIT :top_k
        """)

        result = await self.db.execute(
            stmt,
            {"vec": vec_str, "threshold": threshold, "top_k": top_k},
        )
        rows = result.fetchall()

        entries: list[tuple[KnowledgeEntry, float]] = []
        for row in rows:
            entry = await self.db.get(KnowledgeEntry, row.id)
            if entry:
                entries.append((entry, float(row.similarity)))

        return entries

    # ── Hit 计数 ──

    async def increment_hit(self, entry_id: int) -> None:
        await self.db.execute(
            update(KnowledgeEntry).where(KnowledgeEntry.id == entry_id).values(hit_count=KnowledgeEntry.hit_count + 1)
        )
        await self.db.flush()

    # ── 重新生成所有 embedding ──

    async def reindex_all(self) -> dict:
        """重新生成所有知识条目的 embedding。返回 {total, succeeded, failed}。"""
        result = await self.db.execute(select(KnowledgeEntry).where(KnowledgeEntry.status == "active"))
        entries = result.scalars().all()

        if not embedding_service.available:
            return {"total": len(entries), "succeeded": 0, "failed": len(entries), "error": "embedding 服务未配置"}

        texts = [e.content for e in entries]
        try:
            embeddings = await embedding_service.embed_batch(texts)
        except Exception as exc:
            return {"total": len(entries), "succeeded": 0, "failed": len(entries), "error": str(exc)}

        succeeded = 0
        for entry, emb in zip(entries, embeddings):
            entry.embedding = emb
            succeeded += 1

        await self.db.commit()
        return {"total": len(entries), "succeeded": succeeded, "failed": 0}


def func_count(col):
    """SQL count 聚合。"""
    from sqlalchemy import func
    return func.count(col)
