"""
数据库操作层（简化版 - 全局单连接）
提供灵活、可复用的 PostgreSQL 数据访问接口
"""
from .pool import init_db, close_db, get_session, is_connected
from .base import BaseQuery, QueryCondition, QueryOptions, PageResult
from .queries import TeacherQuery, StudentQuery, ExamQuery, FeedbackQuery, CheatingQuery
from .config import config, DatabaseConfig

__all__ = [
    # 连接管理
    "init_db",
    "close_db",
    "get_session",
    "is_connected",
    # 配置
    "config",
    "DatabaseConfig",
    # 基类
    "BaseQuery",
    "QueryCondition",
    "QueryOptions",
    "PageResult",
    # 查询类
    "TeacherQuery",
    "StudentQuery",
    "ExamQuery",
    "FeedbackQuery",
    "CheatingQuery",
]