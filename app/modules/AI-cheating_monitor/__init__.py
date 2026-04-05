"""
AI 作弊检测模块 (AI-cheating_monitor)

提供两种作弊检测方式：
1. 静态检测 - 考试结束后分析主观题答案相似度 (CodeBERT + AST 模糊匹配)
2. 动态监测 - 考试进行中监测考生行为异常
"""

from .static_detector import StaticCheatingDetector
from .dynamic_detector import DynamicCheatingDetector

__all__ = ["StaticCheatingDetector", "DynamicCheatingDetector"]
