"""wework-bot FastAPI 应用入口。"""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期：启动/关闭时的资源管理。"""
    # 启动时
    from app.database import engine
    from app.redis import init_redis, close_redis
    from app.worker import run_worker

    await init_redis()
    worker_task = asyncio.create_task(run_worker())
    yield
    # 关闭时
    worker_task.cancel()
    try:
        await worker_task
    except asyncio.CancelledError:
        pass
    await close_redis()
    await engine.dispose()


app = FastAPI(
    title="wework-bot",
    description="开源企业微信AI客服系统",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if settings.debug else [],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── 注册路由 ──
from app.api.auth import router as auth_router
from app.api.knowledge import router as knowledge_router
from app.api.stats import router as stats_router
from app.api.wework import router as wework_router

app.include_router(auth_router)
app.include_router(knowledge_router)
app.include_router(stats_router)
app.include_router(wework_router)


@app.get("/health")
async def health():
    return {"status": "ok"}
