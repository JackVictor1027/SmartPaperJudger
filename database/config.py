"""
数据库配置模块

从环境变量读取数据库连接配置。在生产环境中，应通过环境变量注入敏感凭据。
支持的环境变量：
  - PG_HOST: 数据库主机地址（默认: localhost）
  - PG_PORT: 数据库端口（默认: 5433）
  - PG_USER: 数据库用户名（默认: postgres）
  - PG_PASSWORD: 数据库密码（必须设置）
  - PG_DATABASE: 数据库名称（默认: postgres）
"""
import os
from dataclasses import dataclass


@dataclass
class DatabaseConfig:
    """数据库连接配置"""
    host: str = os.getenv("PG_HOST", "localhost")
    port: int = int(os.getenv("PG_PORT", "5433"))
    username: str = os.getenv("PG_USER", "postgres")
    password: str = os.getenv("PG_PASSWORD", "")
    database: str = os.getenv("PG_DATABASE", "postgres")

    @property
    def url(self) -> str:
        """生成 PostgreSQL 连接 URL（使用 asyncpg）"""
        if not self.password:
            raise ValueError(
                "数据库密码未设置。请设置环境变量 PG_PASSWORD 后重试。"
            )
        return f"postgresql+asyncpg://{self.username}:{self.password}@{self.host}:{self.port}/{self.database}"


# 默认配置实例
config = DatabaseConfig()