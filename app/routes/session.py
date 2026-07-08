"""
Session & message API routes.
"""
from fastapi import APIRouter

router = APIRouter(prefix="/api/sessions", tags=["sessions"])


@router.get("/")
async def list_sessions():
    """List sessions with pagination."""
    return {"items": [], "total": 0}


@router.get("/{session_id}")
async def get_session(session_id: int):
    """Get session detail with messages."""
    return {"detail": "not implemented"}


@router.get("/{session_id}/messages")
async def list_messages(session_id: int):
    """List messages in a session."""
    return {"items": [], "total": 0}
