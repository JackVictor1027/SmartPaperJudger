"""
主评分器

作为模块入口，根据题型分发到对应的评分器。
"""

from typing import Optional

from smart_paper_judger_nlp.config.settings import Settings, get_settings
from smart_paper_judger_nlp.core.base import BaseGrader, ModelLoadError
from smart_paper_judger_nlp.core.schemas import GradingInput, GradingOutput
from smart_paper_judger_nlp.description.grader import DescriptionGrader
from smart_paper_judger_nlp.programming.grader import ProgrammingGrader


class PaperGrader:
    """
    主评分器，根据题型分发

    使用策略模式，根据输入的题型选择相应的评分器进行处理。

    Example:
        >>> grader = PaperGrader()
        >>> result = grader.grade(input_data)
        >>> print(result.point)
    """

    def __init__(
        self,
        model_path: Optional[str] = None,
        settings: Optional[Settings] = None,
    ):
        """
        初始化主评分器

        Args:
            model_path: BERT模型路径，为None时使用默认路径
            settings: 配置对象，为None时使用默认配置
        """
        self.settings = settings or get_settings()

        # 初始化主观解答题评分器
        try:
            self.description_grader = DescriptionGrader(
                model_path=model_path or self.settings.MODEL_NAME,
                settings=self.settings,
            )
        except Exception as e:
            raise ModelLoadError(f"主观解答题评分器初始化失败: {e}") from e

        # 初始化主观编程题评分器
        try:
            self.programming_grader = ProgrammingGrader(settings=self.settings)
        except Exception as e:
            raise ModelLoadError(f"主观编程题评分器初始化失败: {e}") from e

    def grade(self, input_data: GradingInput) -> GradingOutput:
        """
        根据题型分发到对应的评分器

        Args:
            input_data: 评分输入数据

        Returns:
            GradingOutput: 评分输出结果

        Raises:
            ValueError: 当题型不支持时
        """
        # 根据题型选择评分器
        if input_data.type == "description":
            return self.description_grader.grade(input_data)
        elif input_data.type == "programming":
            return self.programming_grader.grade(input_data)
        else:
            return GradingOutput(
                success=False,
                point=0,
                review=f"不支持的题型: {input_data.type}",
            )
