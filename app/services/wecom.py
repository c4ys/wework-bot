"""
WeCom (企业微信) API client.
Handles access_token management, message sync, and message sending.
"""
import time
import httpx

from app.config import settings


class WeComClient:
    """Async client for WeCom Customer Service API."""

    BASE_URL = "https://qyapi.weixin.qq.com/cgi-bin/kf"

    def __init__(self):
        self._access_token: str | None = None
        self._token_expires_at: float = 0

    async def _ensure_token(self) -> str:
        """Get valid access_token, refreshing if expired."""
        if self._access_token and time.time() < self._token_expires_at - 300:
            return self._access_token

        async with httpx.AsyncClient() as client:
            resp = await client.get(
                "https://qyapi.weixin.qq.com/cgi-bin/gettoken",
                params={
                    "corpid": settings.wecom_corp_id,
                    "corpsecret": settings.wecom_secret,
                },
            )
            data = resp.json()
            if data.get("errcode") != 0:
                raise RuntimeError(f"Failed to get access_token: {data}")
            self._access_token = data["access_token"]
            self._token_expires_at = time.time() + data.get("expires_in", 7200)
            return self._access_token

    async def sync_msg(
        self,
        cursor: str | None,
        token: str,
        open_kfid: str,
        limit: int = 1000,
    ) -> dict:
        """Pull messages from WeCom via sync_msg API."""
        access_token = await self._ensure_token()
        body: dict = {
            "token": token,
            "open_kfid": open_kfid,
            "limit": limit,
        }
        if cursor:
            body["cursor"] = cursor

        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{self.BASE_URL}/sync_msg",
                params={"access_token": access_token},
                json=body,
            )
            return resp.json()

    async def send_msg(
        self,
        touser: str,
        open_kfid: str,
        msgtype: str = "text",
        content: str = "",
        msgid: str | None = None,
    ) -> dict:
        """Send a message to a customer."""
        access_token = await self._ensure_token()
        body: dict = {
            "touser": touser,
            "open_kfid": open_kfid,
            "msgtype": msgtype,
        }
        if msgtype == "text":
            body["text"] = {"content": content}

        if msgid:
            body["msgid"] = msgid

        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{self.BASE_URL}/send_msg",
                params={"access_token": access_token},
                json=body,
            )
            return resp.json()


wecom_client = WeComClient()
