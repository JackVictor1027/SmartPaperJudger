"""
抽象基类定义

定义评分器的抽象接口，实现策略模式。
"""

from abc import ABC, abstractmethod

from smart_paper_judger_nlp.core.schemas import GradingInput, GradingOutput


class BaseGrader(ABC):
    """
    评分器抽象基类

    所有评分器必须继承此类并实现grade方法。
    """

    @abstractmethod
    def grade(self, input_data: GradingInput) -> GradingOutput:
        """
        执行评分，返回评分结果

        Args:
            input_data: 评分输入数据

        Returns:
            GradingOutput: 评分输出结果
        """
        pass


class GradingError(Exception):
    """评分异常基类"""

    pass


class ModelLoadError(GradingError):
    """模型加载异常"""

    pass


class CodeExecutionError(GradingError):
    """代码执行异常"""

    pass


class ValidationError(GradingError):
    """数据验证异常"""

    pass
