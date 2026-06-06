"""
Smart Paper Judger NLP

一个基于NLP技术的AI自动判题和评分模块。

使用示例:
    >>> from smart_paper_judger_nlp import PaperGrader, GradingInput
    >>> grader = PaperGrader()
    >>> result = grader.grade(input_data)
    >>> print(result.point)
"""

__version__ = "0.1.0"
__author__ = "JackVictor1027"

# 导出主要接口
from smart_paper_judger_nlp.core.grader import PaperGrader
from smart_paper_judger_nlp.core.schemas import GradingInput, GradingOutput

__all__ = [
    "PaperGrader",
    "GradingInput",
    "GradingOutput",
    "__version__",
]
