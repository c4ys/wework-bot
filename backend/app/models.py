"""数据模型 —— 与 CONTEXT.md 领域术语表对齐。"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pgvector.sqlalchemy import Vector
from sqlalchemy import Float, ForeignKey, Integer, String, Text, DateTime, Boolean, Index, func, Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

# ── 常量 ──
VECTOR_DIM = 1536  # text-embedding-3-small 维度


def _utcnow() -> datetime:
    return datetime.utcnow()


def _new_uuid() -> str:
    return uuid.uuid4().hex


# ── User ──

class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    hashed_password: Mapped[str] = mapped_column(String(256), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow, nullable=False)


# ── KnowledgeEntry ──

class KnowledgeEntry(Base):
    __tablename__ = "knowledge_entries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(256), nullable=False, index=True)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    group_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, default=None, index=True)
    status: Mapped[str] = mapped_column(String(16), default="active", nullable=False)  # active | inactive
    hit_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    embedding: Mapped[Optional[list[float]]] = mapped_column(Vector(VECTOR_DIM), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow, onupdate=_utcnow, nullable=False)

    __table_args__ = (
        Index("ix_knowledge_status", "status"),
    )


# ── Session ──

class Session(Base):
    __tablename__ = "sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    open_kfid: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    external_userid: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    status: Mapped[str] = mapped_column(
        String(16), default="active", nullable=False
    )  # active | transferred | closed
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow, nullable=False)
    closed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    messages: Mapped[list["Message"]] = relationship("Message", back_populates="session", order_by="Message.created_at")


# ── Message ──

class Message(Base):
    __tablename__ = "messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[int] = mapped_column(Integer, ForeignKey("sessions.id"), nullable=False, index=True)
    msgid: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    origin: Mapped[str] = mapped_column(
        String(16), nullable=False
    )  # customer | servicer | system
    msgtype: Mapped[str] = mapped_column(String(32), nullable=False)
    content: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    raw_data: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # 原始 JSON
    matched_entry_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("knowledge_entries.id"), nullable=True)
    confidence: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow, nullable=False)

    session: Mapped[Session] = relationship("Session", back_populates="messages")


# ── McpServer ──

class McpServer(Base):
    __tablename__ = "mcp_servers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    transport: Mapped[str] = mapped_column(String(16), nullable=False)  # stdio | http
    command: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)    # stdio
    args: Mapped[Optional[str]] = mapped_column(Text, nullable=True)              # stdio args, JSON array
    url: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)        # http
    headers: Mapped[Optional[str]] = mapped_column(Text, nullable=True)           # JSON object
    env_vars: Mapped[Optional[str]] = mapped_column(Text, nullable=True)          # JSON object
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow, onupdate=_utcnow, nullable=False)


# ── DailyStats ──

class DailyStats(Base):
    __tablename__ = "daily_stats"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    date: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)
    open_kfid: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    total_messages: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    ai_replies: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    transfer_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    session_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow, nullable=False)

    __table_args__ = (
        Index("ix_daily_stats_date_kf", "date", "open_kfid", unique=True),
    )
