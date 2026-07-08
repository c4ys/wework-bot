"""统计 API —— 数据统计与热门问题。"""

from __future__ import annotations

from datetime import date, datetime, timedelta

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.deps import get_current_user
from app.models import DailyStats, KnowledgeEntry, Message, Session, User

router = APIRouter(prefix="/api/stats", tags=["stats"])


class OverviewStats(BaseModel):
    total_messages: int
    ai_replies: int
    transfer_count: int
    session_count: int
    transfer_rate: float  # 0.0 - 1.0


class HitRankItem(BaseModel):
    id: int
    title: str
    hit_count: int


@router.get("/overview", response_model=OverviewStats)
async def overview(
    days: int = Query(default=7, ge=1, le=90),
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """获取概览统计（最近 N 天聚合）。"""
    since = datetime.utcnow() - timedelta(days=days)

    # 消息总数
    total_messages = (await db.execute(
        select(func.count(Message.id)).where(Message.created_at >= since)
    )).scalar_one()

    # AI 回复数（origin=system 且有 matched_entry_id）
    ai_replies = (await db.execute(
        select(func.count(Message.id)).where(
            Message.created_at >= since,
            Message.origin == "system",
            Message.matched_entry_id.isnot(None),
        )
    )).scalar_one()

    # 会话数
    session_count = (await db.execute(
        select(func.count(Session.id)).where(Session.created_at >= since)
    )).scalar_one()

    # 转人工数（status=transferred 的 session）
    transfer_count = (await db.execute(
        select(func.count(Session.id)).where(
            Session.created_at >= since,
            Session.status == "transferred",
        )
    )).scalar_one()

    transfer_rate = transfer_count / session_count if session_count > 0 else 0.0

    return OverviewStats(
        total_messages=total_messages,
        ai_replies=ai_replies,
        transfer_count=transfer_count,
        session_count=session_count,
        transfer_rate=round(transfer_rate, 4),
    )


@router.get("/hits", response_model=list[HitRankItem])
async def hit_ranking(
    limit: int = Query(default=10, ge=1, le=50),
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """知识条目命中排行（热门问题）。"""
    result = await db.execute(
        select(KnowledgeEntry.id, KnowledgeEntry.title, KnowledgeEntry.hit_count)
        .where(KnowledgeEntry.hit_count > 0)
        .order_by(KnowledgeEntry.hit_count.desc())
        .limit(limit)
    )
    return [
        HitRankItem(id=row.id, title=row.title, hit_count=row.hit_count)
        for row in result.all()
    ]


@router.get("/daily")
async def daily_stats(
    days: int = Query(default=7, ge=1, le=90),
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    """按日聚合的统计数据。"""
    since = datetime.utcnow() - timedelta(days=days)
    result = await db.execute(
        select(DailyStats)
        .where(DailyStats.date >= since)
        .order_by(DailyStats.date.desc())
    )
    return [
        {
            "date": s.date.isoformat(),
            "total_messages": s.total_messages,
            "ai_replies": s.ai_replies,
            "transfer_count": s.transfer_count,
            "session_count": s.session_count,
        }
        for s in result.scalars().all()
    ]
