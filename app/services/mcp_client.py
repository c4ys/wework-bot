"""
MCP (Model Context Protocol) client — connects to configured MCP servers
and exposes their tools for LLM function calling.
"""
import logging

logger = logging.getLogger(__name__)


class McpClientManager:
    """
    Manages connections to configured MCP servers.
    For MVP, this is a stub — actual MCP protocol integration
    will use the mcp Python SDK or manual JSON-RPC over stdio/HTTP.
    """

    async def list_tools(self) -> list[dict]:
        """
        List all available tools from all enabled MCP servers.
        Returns tool definitions in OpenAI function-calling format.
        """
        # TODO: connect to each enabled McpServer, call tools/list
        return []

    async def call_tool(self, server_name: str, tool_name: str, arguments: dict) -> dict:
        """
        Call a specific tool on a specific MCP server.
        """
        # TODO: route to correct McpServer, call tools/call
        return {}


mcp_manager = McpClientManager()
