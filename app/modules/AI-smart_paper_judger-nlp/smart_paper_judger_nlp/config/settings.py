"""
全局配置

此模块定义应用的全局配置，包括模型路径、评分权重等。
"""

import os
from pathlib import Path
from typing import Dict


class Settings:
    """全局配置类"""

    # 项目根目录
    BASE_DIR = Path(__file__).parent.parent

    # 模型配置
    MODEL_PATH: str = "bert-base-chinese"
    MODEL_CACHE_DIR: str = str(BASE_DIR / "models")
    MODEL_NAME: str = "bert-base-chinese"

    # 从Hugging Face下载模型时使用的缓存目录
    HF_CACHE_DIR: str = str(BASE_DIR / "models" / "hub")

    # 主观解答题评分权重
    DESCRIPTION_WEIGHTS: Dict[str, float] = {
        "semantic_similarity": 0.5,   # 语义相似度
        "content_completeness": 0.3,  # 内容完整性
        "language_quality": 0.1,      # 语言表达质量
        "compliance": 0.1,            # 合规性
    }

    # 主观编程题评分权重
    PROGRAMMING_WEIGHTS: Dict[str, float] = {
        "functionality": 0.6,   # 功能正确性
        "style": 0.15,         # 代码规范
        "structure": 0.15,     # 代码结构
        "complexity": 0.1,     # 算法效率
    }

    # 代码执行配置
    CODE_EXECUTION_TIMEOUT: int = 5  # 代码执行超时时间（秒），预留接口
    RESTRICTED_EXECUTION: bool = True  # 是否使用受限执行环境

    # 评分阈值
    MIN_SCORE: int = 0
    MAX_SCORE: int = 100

    # 合规性检查
    COMPLIANCE_CHECK_ENABLED: bool = True
    SENSITIVE_WORDS_FILE: str = str(BASE_DIR / "config" / "sensitive_words.txt")


# 全局配置实例
_settings: Settings | None = None


def get_settings() -> Settings:
    """获取全局配置实例（单例模式）"""
    global _settings
    if _settings is None:
        _settings = Settings()
        # 确保模型目录存在
        os.makedirs(_settings.MODEL_CACHE_DIR, exist_ok=True)
        os.makedirs(_settings.HF_CACHE_DIR, exist_ok=True)
    return _settings
