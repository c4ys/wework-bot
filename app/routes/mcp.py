"""
MCP server configuration API routes.
"""
from fastapi import APIRouter

router = APIRouter(prefix="/api/mcp", tags=["mcp"])


@router.get("/servers")
async def list_servers():
    """List MCP server configurations."""
    return {"items": [], "total": 0}


@router.post("/servers")
async def create_server():
    """Create a new MCP server configuration."""
    return {"detail": "not implemented"}


@router.get("/servers/{server_id}")
async def get_server(server_id: int):
    """Get an MCP server configuration."""
    return {"detail": "not implemented"}


@router.put("/servers/{server_id}")
async def update_server(server_id: int):
    """Update an MCP server configuration."""
    return {"detail": "not implemented"}


@router.delete("/servers/{server_id}")
async def delete_server(server_id: int):
    """Delete an MCP server configuration."""
    return {"detail": "not implemented"}
