"""
WeCom callback endpoint — receives kf_msg_or_event notifications,
enqueues to Redis for async processing.
"""
from fastapi import APIRouter, Request, Response

router = APIRouter(prefix="/api/wecom", tags=["wecom"])


@router.get("/callback")
async def verify_callback(request: Request):
    """
    WeCom URL verification (GET).
    Responds with echostr to confirm the callback URL is owned by us.
    """
    # TODO: implement signature verification & echostr decryption
    return Response(content="ok")


@router.post("/callback")
async def receive_callback(request: Request):
    """
    Receive kf_msg_or_event callback (POST).
    Enqueue {token, open_kfid} to Redis for async processing.
    """
    # TODO: decrypt XML body, extract Token + OpenKfId, enqueue to Redis
    return Response(content="success")
