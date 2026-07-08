"""
Statistics API routes.
"""
from fastapi import APIRouter

router = APIRouter(prefix="/api/stats", tags=["stats"])


@router.get("/overview")
async def overview():
    """Dashboard overview: total messages, AI replies, transfer count & rate."""
    return {
        "total_messages": 0,
        "ai_replies": 0,
        "transfer_count": 0,
        "transfer_rate": 0.0,
    }


@router.get("/hot-entries")
async def hot_entries():
    """Top hit knowledge entries."""
    return {"items": [], "total": 0}
