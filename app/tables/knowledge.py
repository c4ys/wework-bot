"""
Knowledge base tables.
"""
from piccolo.columns import (
    Varchar,
    Text,
    Integer,
    Boolean,
    ForeignKey,
    Timestamptz,
)
from piccolo.columns.defaults.timestamptz import TimestamptzNow
from piccolo.table import Table


class KnowledgeGroup(Table, tablename="knowledge_group"):
    """
    Knowledge entry grouping (reserved for future use in MVP v1).
    Flat structure in MVP — all entries belong to a single default group.
    """

    name = Varchar(length=100)
    parent = ForeignKey(references="self", null=True, default=None)
    created_at = Timestamptz(default=TimestamptzNow())


class KnowledgeEntry(Table, tablename="knowledge_entry"):
    """
    A single FAQ entry in the knowledge base.
    Contains question title, answer content, and embedding vector for semantic search.
    """

    title = Varchar(length=500)
    content = Text()
    # Embedding vector stored as comma-separated float string;
    # pgvector column is added via raw SQL migration.
    embedding = Text(null=True, default=None)
    status = Varchar(length=20, default="active")  # 'active' | 'inactive'
    hit_count = Integer(default=0)
    group = ForeignKey(references=KnowledgeGroup, null=True, default=None)
    created_at = Timestamptz(default=TimestamptzNow())
    updated_at = Timestamptz(
        default=TimestamptzNow(),
        auto_update=TimestamptzNow(),
    )
