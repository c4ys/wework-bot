"""企微集成服务 —— 回调处理、sync_msg 拉取、send_msg 发送。"""

from __future__ import annotations

import json
import time
from typing import Optional

import httpx
from loguru import logger

from app.config import settings
from app.redis import get_redis


class WeWorkService:
    """企业微信微信客服 API 封装。"""

    def __init__(self) -> None:
        self._http = httpx.AsyncClient(timeout=httpx.Timeout(30.0))
        self._access_token: str | None = None
        self._token_expires_at: float = 0.0

    # ── access_token ──

    async def _get_access_token(self) -> str:
        """获取或刷新 access_token。"""
        now = time.time()
        if self._access_token and now < self._token_expires_at - 60:
            return self._access_token

        if not settings.wework_corp_id or not settings.wework_api_secret:
            raise RuntimeError("企微 CorpID 或 API Secret 未配置")

        resp = await self._http.get(
            "https://qyapi.weixin.qq.com/cgi-bin/gettoken",
            params={
                "corpid": settings.wework_corp_id,
                "corpsecret": settings.wework_api_secret.get_secret_value() if settings.wework_api_secret else "",
            },
        )
        data = resp.json()
        if data.get("errcode") != 0:
            raise RuntimeError(f"获取 access_token 失败: {data}")

        self._access_token = data["access_token"]
        self._token_expires_at = now + data.get("expires_in", 7200)
        return self._access_token

    # ── sync_msg: 拉取消息 ──

    async def sync_msg(
        self,
        *,
        token: str,
        open_kfid: str,
        cursor: str | None = None,
        limit: int = 500,
    ) -> dict:
        """从企微拉取客服消息列表。

        Args:
            token: 回调事件中的 Token
            open_kfid: 客服账号 ID
            cursor: 分页游标（首次不传）
            limit: 单次拉取数量

        Returns: API 响应的完整 dict，含 msg_list、next_cursor、has_more
        """
        access_token = await self._get_access_token()
        body: dict = {
            "token": token,
            "open_kfid": open_kfid,
            "limit": limit,
            "voice_format": 0,
        }
        if cursor:
            body["cursor"] = cursor

        resp = await self._http.post(
            f"https://qyapi.weixin.qq.com/cgi-bin/kf/sync_msg?access_token={access_token}",
            json=body,
        )
        data = resp.json()
        if data.get("errcode") != 0:
            logger.error(f"sync_msg 失败: {data}")
            raise RuntimeError(f"sync_msg 失败: {data}")
        return data

    # ── send_msg: 发送消息 ──

    async def send_msg(
        self,
        *,
        open_kfid: str,
        external_userid: str,
        msgtype: str = "text",
        content: str = "",
        msgid: str | None = None,
    ) -> dict:
        """向客户发送消息。

        Args:
            open_kfid: 客服账号 ID
            external_userid: 客户 ID
            msgtype: 消息类型（text / image / voice / ...）
            content: 消息内容（text 类型时生效）
            msgid: 回复的消息 ID（可选）

        Returns: API 响应 dict
        """
        access_token = await self._get_access_token()
        body: dict = {
            "touser": external_userid,
            "open_kfid": open_kfid,
            "msgtype": msgtype,
        }

        if msgtype == "text":
            body["text"] = {"content": content}

        if msgid:
            body["msgid"] = msgid

        resp = await self._http.post(
            f"https://qyapi.weixin.qq.com/cgi-bin/kf/send_msg?access_token={access_token}",
            json=body,
        )
        data = resp.json()
        if data.get("errcode") != 0:
            logger.error(f"send_msg 失败: {data}")
        return data

    # ── 客户基础信息 ──

    async def get_customer_info(self, external_userid: str) -> dict:
        """获取客户基础信息。"""
        access_token = await self._get_access_token()
        resp = await self._http.post(
            f"https://qyapi.weixin.qq.com/cgi-bin/kf/customer/get_upgrade_service_config?access_token={access_token}",
            json={"external_userid": external_userid},
        )
        return resp.json()

    async def close(self) -> None:
        await self._http.aclose()


# 全局单例
wework_service = WeWorkService()
