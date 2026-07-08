"""
Knowledge base API routes.
"""
from fastapi import APIRouter

router = APIRouter(prefix="/api/knowledge", tags=["knowledge"])


@router.get("/entries")
async def list_entries():
    """List all knowledge entries."""
    return {"items": [], "total": 0}


@router.post("/entries")
async def create_entry():
    """Create a new knowledge entry."""
    return {"detail": "not implemented"}


@router.get("/entries/{entry_id}")
async def get_entry(entry_id: int):
    """Get a single knowledge entry."""
    return {"detail": "not implemented"}


@router.put("/entries/{entry_id}")
async def update_entry(entry_id: int):
    """Update a knowledge entry."""
    return {"detail": "not implemented"}


@router.delete("/entries/{entry_id}")
async def delete_entry(entry_id: int):
    """Delete a knowledge entry."""
    return {"detail": "not implemented"}
