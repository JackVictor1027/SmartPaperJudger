"""
数据库配置模块（简化版）
"""
from dataclasses import dataclass


@dataclass
class DatabaseConfig:
    """数据库连接配置"""
    host: str = "localhost"
    port: int = 5433
    username: str = "postgres"
    password: str = "123456"
    database: str = "postgres"  # 使用 postgres 而不是 public

    @property
    def url(self) -> str:
        """生成 PostgreSQL 连接 URL（使用 asyncpg）"""
        return f"postgresql+asyncpg://{self.username}:{self.password}@{self.host}:{self.port}/{self.database}"


# 默认配置实例
config = DatabaseConfig()