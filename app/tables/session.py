"""
Session and message tables.
"""
from piccolo.columns import (
    Varchar,
    Text,
    Integer,
    Float,
    ForeignKey,
    Timestamptz,
    JSONB,
)
from piccolo.columns.defaults.timestamptz import TimestamptzNow
from piccolo.table import Table


class Session(Table, tablename="session"):
    """
    A customer service session — one continuous conversation between
    a Customer and the system (or human servicer).
    """

    open_kfid = Varchar(length=100)  # WeCom KF account ID
    external_userid = Varchar(length=100)  # Customer ID
    # Session stage: 'ai_serving' | 'transferred' | 'human_serving' | 'closed'
    status = Varchar(length=20, default="ai_serving")
    servicer_userid = Varchar(length=100, null=True, default=None)
    created_at = Timestamptz(default=TimestamptzNow())
    updated_at = Timestamptz(
        default=TimestamptzNow(),
        auto_update=TimestamptzNow(),
    )
    closed_at = Timestamptz(null=True, default=None)


class Message(Table, tablename="message"):
    """
    A single message within a session.
    Tracks origin, type, content, and match result for analytics.
    """

    session = ForeignKey(references=Session)
    msgid = Varchar(length=200)  # WeCom message ID (may repeat across accounts)
    # origin: 'customer' | 'servicer' | 'system'
    origin = Varchar(length=20, default="customer")
    msgtype = Varchar(length=30)  # 'text' | 'image' | 'voice' | 'event' etc.
    content = Text(null=True, default=None)  # text body
    media_id = Varchar(length=200, null=True, default=None)  # for media msgs
    raw_data = JSONB(null=True, default=None)  # full raw WeCom message payload
    # If this message triggered a KB match:
    matched_entry = ForeignKey(
        references="app.tables.knowledge.KnowledgeEntry",
        null=True,
        default=None,
    )
    confidence = Float(null=True, default=None)  # cosine similarity score
    created_at = Timestamptz(default=TimestamptzNow())
