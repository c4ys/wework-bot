"""消息队列 Worker —— 消费 Redis 队列中的回调事件，调用企微 sync_msg 拉取并处理消息。"""

from __future__ import annotations

import asyncio
import json

from loguru import logger
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import async_session_factory
from app.models import Message, Session
from app.redis import get_redis
from app.services.wework import wework_service
from app.services.pipeline import Router


async def process_message(msg: dict, db: AsyncSession) -> None:
    """处理单条企微消息。

    Args:
        msg: sync_msg 返回的 msg_list 元素
        db: 数据库会话
    """
    msgid = msg.get("msgid", "")
    origin_map = {3: "customer", 4: "system", 5: "servicer"}
    origin = origin_map.get(msg.get("origin", 3), "customer")
    msgtype = msg.get("msgtype", "text")
    external_userid = msg.get("external_userid", "")
    open_kfid = msg.get("open_kfid", "")

    # 提取文本内容
    content = None
    if msgtype == "text":
        content = msg.get("text", {}).get("content", "")
    elif msgtype == "event":
        # 系统事件（进入会话、状态变更等），不处理
        return

    if not content:
        # 非文本消息（图片、语音等），MVP 不处理
        return

    # 查找或创建 Session
    result = await db.execute(
        select(Session)
        .where(
            Session.open_kfid == open_kfid,
            Session.external_userid == external_userid,
            Session.status == "active",
        )
        .order_by(Session.created_at.desc())
        .limit(1)
    )
    session = result.scalar_one_or_none()

    if session is None:
        session = Session(
            open_kfid=open_kfid,
            external_userid=external_userid,
            status="active",
        )
        db.add(session)
        await db.flush()

    # 保存入站消息
    entry = Message(
        session_id=session.id,
        msgid=msgid,
        origin=origin,
        msgtype=msgtype,
        content=content,
        raw_data=json.dumps(msg, ensure_ascii=False),
    )
    db.add(entry)
    await db.flush()

    # 只处理客户消息
    if origin != "customer":
        await db.commit()
        return

    # ── 核心：路由消息到管道 ──
    router = Router(db)
    result = await router.route(
        session_id=session.id,
        query_text=content,
        msgid=msgid,
    )

    # ── 处理管道结果 ──
    if result.action == "faq_reply":
        # 保存系统回复
        reply_msg = Message(
            session_id=session.id,
            msgid=f"reply_{msgid}",
            origin="system",
            msgtype="text",
            content=result.reply_content,
            matched_entry_id=result.matched_entry.id if result.matched_entry else None,
            confidence=result.confidence,
        )
        db.add(reply_msg)

        # 发送消息到企微
        try:
            await wework_service.send_msg(
                open_kfid=open_kfid,
                external_userid=external_userid,
                msgtype="text",
                content=result.reply_content or "",
                msgid=msgid,
            )
        except Exception as e:
            logger.error(f"发送消息失败: {e}")

    elif result.action == "transfer":
        session.status = "transferred"
        # 转人工时通知客户
        try:
            await wework_service.send_msg(
                open_kfid=open_kfid,
                external_userid=external_userid,
                msgtype="text",
                content="您的问题已转接人工客服，请稍候。",
                msgid=msgid,
            )
        except Exception as e:
            logger.error(f"转人工通知失败: {e}")

    await db.commit()


async def run_worker() -> None:
    """后台 Worker 主循环 —— 从 Redis 队列获取回调事件并处理。"""
    redis = get_redis()
    logger.info("消息 Worker 已启动")

    while True:
        try:
            # BRPOP 阻塞等待新任务
            result = await redis.brpop(settings.msg_queue_name, timeout=settings.msg_queue_block_ms // 1000)
            if result is None:
                continue

            _, task_data = result
            task = json.loads(task_data)
            token = task["token"]
            open_kfid = task["open_kfid"]

            # 循环拉取 sync_msg 直到拉空
            cursor = None
            async with async_session_factory() as db:
                while True:
                    try:
                        resp = await wework_service.sync_msg(
                            token=token,
                            open_kfid=open_kfid,
                            cursor=cursor,
                        )
                        msg_list = resp.get("msg_list", [])
                        for msg in msg_list:
                            await process_message(msg, db)

                        if not resp.get("has_more"):
                            break
                        cursor = resp.get("next_cursor")
                    except Exception as e:
                        logger.error(f"sync_msg 失败: {e}")
                        break

        except asyncio.CancelledError:
            logger.info("消息 Worker 已停止")
            break
        except Exception as e:
            logger.exception(f"Worker 异常: {e}")
            await asyncio.sleep(1)
