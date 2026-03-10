"""
主观解答题评分器

实现主观解答题的综合评分逻辑。
"""

from typing import Optional

from smart_paper_judger_nlp.config.settings import Settings
from smart_paper_judger_nlp.core.base import BaseGrader
from smart_paper_judger_nlp.core.schemas import GradingInput, GradingOutput
from smart_paper_judger_nlp.description.compliance_checker import ComplianceChecker
from smart_paper_judger_nlp.description.language_checker import LanguageChecker
from smart_paper_judger_nlp.description.semantic_analyzer import SemanticAnalyzer


class DescriptionGrader(BaseGrader):
    """
    主观解答题评分器

    使用语义分析、语言检查、合规性检查等多维度进行评分。

    Attributes:
        semantic_analyzer: 语义相似度分析器
        language_checker: 语言表达质量检查器
        compliance_checker: 内容合规性检查器
        settings: 配置对象
    """

    def __init__(
        self,
        model_path: str,
        settings: Optional[Settings] = None,
    ):
        """
        初始化主观解答题评分器

        Args:
            model_path: BERT模型路径
            settings: 配置对象
        """
        self.settings = settings or Settings()

        # 初始化各分析器
        self.semantic_analyzer = SemanticAnalyzer(model_path)
        self.language_checker = LanguageChecker()
        self.compliance_checker = ComplianceChecker(
            sensitive_words_file=self.settings.SENSITIVE_WORDS_FILE
            if hasattr(self.settings, "SENSITIVE_WORDS_FILE")
            else None
        )

    def grade(self, input_data: GradingInput) -> GradingOutput:
        """
        执行主观解答题评分

        Args:
            input_data: 评分输入数据

        Returns:
            GradingOutput: 评分输出结果
        """
        # 1. 零分判定
        zero_score_reason = self._check_zero_score(input_data)
        if zero_score_reason:
            return GradingOutput(
                success=True,
                point=0,
                review=zero_score_reason,
            )

        # 2. 各维度评分
        scores = {
            "semantic_similarity": self.semantic_analyzer.analyze(
                input_data.answer, input_data.reference_answer
            ),
            "content_completeness": self._check_completeness(input_data),
            "language_quality": self.language_checker.check(input_data.answer),
            "compliance": self.compliance_checker.check(input_data.answer),
        }

        # 3. 检查合规性，如果不合规直接返回0分
        if scores["compliance"] == 0:
            return GradingOutput(
                success=True,
                point=0,
                review="答案包含违规内容，无法评分。",
            )

        # 4. 加权计算总分
        weights = self.settings.DESCRIPTION_WEIGHTS
        total_score = sum(
            scores[key] * weights.get(key, 0)
            for key in scores
            if key in weights
        )

        # 5. 生成评语
        review = self._generate_review(scores, int(round(total_score)))

        return GradingOutput(
            success=True,
            point=int(round(total_score)),
            review=review,
            details=scores,
        )

    def _check_zero_score(self, input_data: GradingInput) -> str | None:
        """
        检查是否应该给零分

        Args:
            input_data: 评分输入数据

        Returns:
            零分原因，如果不应该给零分则返回None
        """
        # 检查答案是否为空
        if not input_data.answer or not input_data.answer.strip():
            return "答案为空。"

        # 检查答案是否过于简短
        if len(input_data.answer.strip()) < 5:
            return "答案过于简短，无法有效评分。"

        # 检查答案是否与题干完全无关
        # 这里使用简单的关键词匹配，可以改进
        question_words = set(input_data.question)
        answer_words = set(input_data.answer)
        if not question_words & answer_words:
            # 如果答案和问题没有任何共同字符
            return "答案与问题无关。"

        return None

    def _check_completeness(self, input_data: GradingInput) -> int:
        """
        检查内容完整性

        Args:
            input_data: 评分输入数据

        Returns:
            完整性分数（0-100）
        """
        normalized_answer = (
            input_data.answer.replace(" ", "").replace("\n", "").strip()
        )

        if not input_data.scoring_points:
            # 没有评分要点时，使用答案长度粗略估算完整性
            answer_length = len(normalized_answer)
            if answer_length < 20:
                return 60
            elif answer_length < 50:
                return 75
            elif answer_length < 100:
                return 85
            else:
                return 90

        # 有评分要点时，通过要点在答案中的“字符覆盖率”来衡量完整性，
        # 以适配中文场景下词语顺序变化但语义一致的情况。
        covered_points = 0
        answer_chars = set(normalized_answer)

        for point in input_data.scoring_points:
            normalized_point = (
                point.replace(" ", "").replace("\n", "").strip()
            )
            if not normalized_point:
                continue

            point_chars = set(normalized_point)
            if not point_chars:
                continue

            overlap_ratio = len(point_chars & answer_chars) / len(point_chars)
            # 当评分要点中大部分字符都出现在答案中时，认为该要点被覆盖
            if overlap_ratio >= 0.6:
                covered_points += 1

        # 计算覆盖率并映射到 0–100
        coverage = (
            covered_points / len(input_data.scoring_points)
            if input_data.scoring_points
            else 0.5
        )
        return int(round(max(0.0, min(1.0, coverage)) * 100))

    def _generate_review(self, scores: dict, total_score: int) -> str:
        """
        生成评语

        Args:
            scores: 各维度分数
            total_score: 总分

        Returns:
            评语文本
        """
        reviews = []

        # 根据总分给出总体评价
        if total_score >= 90:
            reviews.append("回答非常出色！")
        elif total_score >= 80:
            reviews.append("回答很好。")
        elif total_score >= 70:
            reviews.append("回答基本正确，但还有提升空间。")
        elif total_score >= 60:
            reviews.append("回答基本符合要求，建议进一步充实内容。")
        else:
            reviews.append("回答需要改进，请参考标准答案完善。")

        # 根据各维度分数给出具体建议
        if scores["semantic_similarity"] < 70:
            reviews.append("与参考答案的语义相似度较低，请仔细审题。")

        if scores["content_completeness"] < 70:
            reviews.append("内容不够完整，请检查是否遗漏了重要要点。")

        if scores["language_quality"] < 70:
            reviews.append("语言表达有待提高，注意语法和标点符号的使用。")

        return " ".join(reviews)
