"""
MCP (Model Context Protocol) server configuration tables.
"""
from piccolo.columns import (
    Varchar,
    Boolean,
    Timestamptz,
    JSONB,
)
from piccolo.columns.defaults.timestamptz import TimestamptzNow
from piccolo.table import Table


class McpServer(Table, tablename="mcp_server"):
    """
    An external MCP Server connection configuration.
    Supports stdio (command + args) and HTTP transport.
    """

    name = Varchar(length=100)  # display name
    transport = Varchar(length=20, default="stdio")  # 'stdio' | 'http'
    # stdio transport:
    command = Varchar(length=500, null=True, default=None)
    args = JSONB(null=True, default=None)  # list of CLI args
    # http transport:
    url = Varchar(length=500, null=True, default=None)
    headers = JSONB(null=True, default=None)  # dict of HTTP headers
    # shared:
    env_vars = JSONB(null=True, default=None)  # dict of env vars
    is_enabled = Boolean(default=True)
    created_at = Timestamptz(default=TimestamptzNow())
    updated_at = Timestamptz(
        default=TimestamptzNow(),
        auto_update=TimestamptzNow(),
    )
