"""核心模块

包含主评分器、数据模型和抽象基类。
"""

from smart_paper_judger_nlp.core.base import BaseGrader
from smart_paper_judger_nlp.core.grader import PaperGrader
from smart_paper_judger_nlp.core.schemas import (
    ErrorInfo,
    GradingInput,
    GradingOutput,
    TestCase,
)

__all__ = [
    "BaseGrader",
    "PaperGrader",
    "GradingInput",
    "GradingOutput",
    "TestCase",
    "ErrorInfo",
]
