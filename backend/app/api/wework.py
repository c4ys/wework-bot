"""企微回调端点 —— 接收事件推送并入队 Redis。"""

from __future__ import annotations

import hashlib
import json

import defusedxml.ElementTree as ET
from fastapi import APIRouter, Query, Request, Response, status
from loguru import logger

from app.config import settings

router = APIRouter(prefix="/api/wework", tags=["wework"])


def _verify_signature(signature: str, timestamp: str, nonce: str, echostr: str | None = None) -> bool:
    """验证企微回调签名。"""
    if not settings.wework_token:
        logger.warning("企微 Token 未配置，跳过签名验证")
        return True
    params = sorted([settings.wework_token, timestamp, nonce])
    if echostr:
        params.append(echostr)
    sha1 = hashlib.sha1("".join(params).encode()).hexdigest()
    return sha1 == signature


@router.get("/callback")
async def verify_callback(
    msg_signature: str = Query(alias="msg_signature"),
    timestamp: str = Query(),
    nonce: str = Query(),
    echostr: str = Query(),
):
    """企微回调 URL 验证（GET 请求，首次配置时）。"""
    if _verify_signature(msg_signature, timestamp, nonce, echostr):
        # TODO: 解密 echostr 并返回
        # 当前简化实现：直接返回 echostr（若未配置 encoding_aes_key 则跳过加解密）
        return Response(content=echostr, media_type="text/plain")
    return Response(content="signature verification failed", status_code=403)


@router.post("/callback")
async def receive_callback(
    request: Request,
    msg_signature: str = Query(alias="msg_signature"),
    timestamp: str = Query(),
    nonce: str = Query(),
):
    """接收企微回调事件（POST 请求）。"""
    body = await request.body()
    logger.info(f"收到企微回调: timestamp={timestamp}, nonce={nonce}, body_len={len(body)}")

    # 解析 XML，提取 Token 和 OpenKfId
    try:
        root = ET.fromstring(body)
        encrypt_elem = root.find("Encrypt")
        if encrypt_elem is None or not encrypt_elem.text:
            logger.warning("回调 XML 缺少 Encrypt 字段")
            return Response(content="invalid xml", status_code=400)

        # TODO: 完整加解密实现
        # 当前简化：直接解析（仅当未配置 encoding_aes_key 时可用）
        msg_type = root.findtext("MsgType")
        event = root.findtext("Event")
        token = root.findtext("Token")
        open_kfid = root.findtext("OpenKfId")

        if token and open_kfid:
            # 入队 Redis，由 Worker 异步消费
            from app.redis import get_redis
            redis = get_redis()
            task = json.dumps({"token": token, "open_kfid": open_kfid, "timestamp": timestamp})
            await redis.rpush(settings.msg_queue_name, task)
            logger.info(f"回调入队: open_kfid={open_kfid}")

    except ET.ParseError as e:
        logger.error(f"XML 解析失败: {e}")
        return Response(content="parse error", status_code=400)

    # 立即返回 200，不阻塞企微
    return Response(content="success")
