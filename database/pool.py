"""
数据库连接模块（全局单连接模式）
"""
from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.pool import NullPool
import logging

from .config import config

logger = logging.getLogger(__name__)

# 全局引擎和会话工厂
_engine = None
_session_factory = None


def init_db(echo: bool = False):
    """初始化数据库连接"""
    global _engine, _session_factory

    _engine = create_async_engine(
        config.url,
        echo=echo,
        poolclass=NullPool,  # 禁用连接池，每次都创建新连接
    )
    _session_factory = async_sessionmaker(
        bind=_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )

    logger.info(f"Database connected: {config.host}:{config.port}/{config.database}")


async def close_db():
    """关闭数据库连接"""
    global _engine, _session_factory

    if _engine:
        await _engine.dispose()
        _engine = None
        _session_factory = None
        logger.info("Database connection closed")


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """获取数据库会话（依赖注入用）"""
    if _session_factory is None:
        raise RuntimeError("Database not initialized. Call init_db() first.")

    async with _session_factory() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        # 上下文管理器会自动关闭会话，无需手动 close


def is_connected() -> bool:
    """检查是否已连接"""
    return _engine is not None
