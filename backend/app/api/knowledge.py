"""知识库 API —— 管理知识条目。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.deps import get_current_user
from app.models import User
from app.services.knowledge import KnowledgeService

router = APIRouter(prefix="/api/knowledge", tags=["knowledge"])


# ── Schemas ──

class KnowledgeCreate(BaseModel):
    title: str = Field(min_length=1, max_length=256)
    content: str = Field(min_length=1)


class KnowledgeUpdate(BaseModel):
    title: str | None = Field(default=None, max_length=256)
    content: str | None = None
    status: str | None = None  # active | inactive


class KnowledgeItem(BaseModel):
    id: int
    title: str
    content: str
    status: str
    hit_count: int
    has_embedding: bool

    model_config = {"from_attributes": True}

    @classmethod
    def from_entry(cls, entry) -> "KnowledgeItem":
        return cls(
            id=entry.id,
            title=entry.title,
            content=entry.content,
            status=entry.status,
            hit_count=entry.hit_count,
            has_embedding=entry.embedding is not None,
        )


class KnowledgeListResponse(BaseModel):
    items: list[KnowledgeItem]
    total: int
    offset: int
    limit: int


class SearchResult(BaseModel):
    id: int
    title: str
    content: str
    confidence: float


class SearchResponse(BaseModel):
    results: list[SearchResult]


class ReindexResponse(BaseModel):
    total: int
    succeeded: int
    failed: int
    error: str | None = None


# ── Routes ──

@router.post("", response_model=KnowledgeItem, status_code=status.HTTP_201_CREATED)
async def create_entry(
    body: KnowledgeCreate,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """创建知识条目并生成 embedding。"""
    svc = KnowledgeService(db)
    entry = await svc.create(title=body.title, content=body.content)
    return KnowledgeItem.from_entry(entry)


@router.put("/{entry_id}", response_model=KnowledgeItem)
async def update_entry(
    entry_id: int,
    body: KnowledgeUpdate,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """更新知识条目。内容变更时自动重新生成 embedding。"""
    svc = KnowledgeService(db)
    entry = await svc.update(
        entry_id,
        title=body.title,
        content=body.content,
        status=body.status,
    )
    if entry is None:
        raise HTTPException(status_code=404, detail="知识条目不存在")
    return KnowledgeItem.from_entry(entry)


@router.delete("/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_entry(
    entry_id: int,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """删除知识条目。"""
    svc = KnowledgeService(db)
    deleted = await svc.delete(entry_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="知识条目不存在")


@router.get("", response_model=KnowledgeListResponse)
async def list_entries(
    status: str | None = Query(default="active"),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """列出知识条目。"""
    svc = KnowledgeService(db)
    items, total = await svc.list_all(status=status, offset=offset, limit=limit)
    return KnowledgeListResponse(
        items=[KnowledgeItem.from_entry(e) for e in items],
        total=total,
        offset=offset,
        limit=limit,
    )


@router.get("/search", response_model=SearchResponse)
async def search_entries(
    q: str = Query(min_length=1),
    top_k: int = Query(default=5, ge=1, le=10),
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """向量语义搜索知识条目（调试用）。"""
    from app.config import settings

    svc = KnowledgeService(db)
    results = await svc.vector_search(q, top_k=top_k, threshold=settings.vector_match_threshold)
    return SearchResponse(
        results=[
            SearchResult(id=e.id, title=e.title, content=e.content, confidence=round(c, 4))
            for e, c in results
        ]
    )


@router.post("/reindex", response_model=ReindexResponse)
async def reindex_all(
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """重新生成所有知识条目的 embedding。"""
    svc = KnowledgeService(db)
    result = await svc.reindex_all()
    return ReindexResponse(**result)
