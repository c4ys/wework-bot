"""数据库初始化脚本 —— 建表、创建默认管理员。

用法:
    python -m app.init_db          # 建表 + 种子数据
    python -m app.init_db --drop   # 先删除所有表再重建
"""

from __future__ import annotations

import argparse

from loguru import logger
from sqlalchemy import select, text

from app.config import settings
from app.database import async_session_factory, engine, Base
from app.models import *  # noqa: F403 — 注册所有模型
from app.models import User
from app.security import hash_password


async def create_tables(drop_first: bool = False) -> None:
    """创建所有数据库表。"""
    async with engine.begin() as conn:
        if drop_first:
            await conn.run_sync(Base.metadata.drop_all)
            logger.info("已删除所有表")
        await conn.run_sync(Base.metadata.create_all)
        logger.info("数据库表创建完成")

    # 启用 pgvector 扩展
    async with engine.begin() as conn:
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))


async def seed_admin() -> None:
    """创建默认管理员账号。"""
    async with async_session_factory() as db:
        result = await db.execute(
            select(User).where(User.username == settings.admin_default_username)
        )
        if result.scalar_one_or_none() is not None:
            logger.info(f"管理员 '{settings.admin_default_username}' 已存在，跳过")
            return

        user = User(
            username=settings.admin_default_username,
            hashed_password=hash_password(
                settings.admin_default_password.get_secret_value()
            ),
            is_active=True,
        )
        db.add(user)
        await db.commit()
        logger.info(f"默认管理员已创建: {settings.admin_default_username}")


async def main(drop_first: bool = False) -> None:
    await create_tables(drop_first)
    await seed_admin()
    logger.info("数据库初始化完成")


if __name__ == "__main__":
    import asyncio

    parser = argparse.ArgumentParser()
    parser.add_argument("--drop", action="store_true", help="先删除所有表再重建")
    args = parser.parse_args()

    asyncio.run(main(drop_first=args.drop))
