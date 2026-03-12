"""
AI阅卷服务模块

提供对smart-paper-judger-nlp模块的封装，
用于主观题（解答题和编程题）的自动评分和反馈。
"""

import logging
from typing import Optional, Dict, Any, List
from smart_paper_judger_nlp import PaperGrader, GradingInput, GradingOutput

logger = logging.getLogger(__name__)


# 全局评分器实例（单例模式）
_grader_instance: Optional[PaperGrader] = None


def get_grader() -> PaperGrader:
    """
    获取评分器单例实例

    Returns:
        PaperGrader: 评分器实例
    """
    global _grader_instance
    if _grader_instance is None:
        logger.info("初始化AI阅卷评分器...")
        _grader_instance = PaperGrader()
        logger.info("AI阅卷评分器初始化完成")
    return _grader_instance


class AIGradingRequest:
    """AI阅卷请求模型"""

    def __init__(
        self,
        question_type: str,  # "description" 或 "programming"
        question: str,  # 题目内容
        answer: str,  # 学生答案
        reference_answer: str,  # 参考答案
        scoring_points: Optional[List[str]] = None,  # 评分要点（可选）
        test_cases: Optional[List[Dict[str, Any]]] = None,  # 测试用例（编程题）
    ):
        self.question_type = question_type
        self.question = question
        self.answer = answer
        self.reference_answer = reference_answer
        self.scoring_points = scoring_points or []
        self.test_cases = test_cases or []


class AIGradingResult:
    """AI阅卷结果模型"""

    def __init__(
        self,
        success: bool,
        point: float,
        review: str,
        details: Optional[Dict[str, float]] = None,
        error_message: Optional[str] = None,
    ):
        self.success = success
        self.point = point
        self.review = review
        self.details = details or {}
        self.error_message = error_message

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "success": self.success,
            "point": self.point,
            "review": self.review,
            "details": self.details,
            "error_message": self.error_message,
        }


def grade_subjective_question(request: AIGradingRequest) -> AIGradingResult:
    """
    使用AI对主观题进行评分

    Args:
        request: AI阅卷请求对象

    Returns:
        AIGradingResult: 评分结果对象
    """
    try:
        # 验证题型
        if request.question_type not in ["description", "programming"]:
            return AIGradingResult(
                success=False,
                point=0.0,
                review="",
                error_message=f"不支持的题型: {request.question_type}，仅支持 'description' 或 'programming'"
            )

        # 构建输入数据
        input_data = {
            "type": request.question_type,
            "question": request.question,
            "answer": request.answer,
            "reference_answer": request.reference_answer,
        }

        # 添加可选参数
        if request.scoring_points:
            input_data["scoring_points"] = request.scoring_points
        if request.test_cases:
            input_data["test_cases"] = request.test_cases

        # 创建评分输入对象
        grading_input = GradingInput(**input_data)

        # 获取评分器并执行评分
        grader = get_grader()
        result: GradingOutput = grader.grade(grading_input)

        # 记录评分结果
        logger.info(
            f"AI评分完成 - 题型: {request.question_type}, "
            f"得分: {result.point}, 评语长度: {len(result.review)}"
        )

        # 返回结果
        return AIGradingResult(
            success=True,
            point=result.point,
            review=result.review,
            details=result.details if result.details else {},
            error_message=None,
        )

    except Exception as e:
        logger.error(f"AI评分失败: {str(e)}", exc_info=True)
        return AIGradingResult(
            success=False,
            point=0.0,
            review="",
            error_message=f"AI评分服务异常: {str(e)}"
        )


def grade_description_question(
    question: str,
    answer: str,
    reference_answer: str,
    scoring_points: Optional[List[str]] = None,
) -> AIGradingResult:
    """
    评分主观解答题

    Args:
        question: 题目内容
        answer: 学生答案
        reference_answer: 参考答案
        scoring_points: 评分要点列表（可选）

    Returns:
        AIGradingResult: 评分结果
    """
    request = AIGradingRequest(
        question_type="description",
        question=question,
        answer=answer,
        reference_answer=reference_answer,
        scoring_points=scoring_points,
    )
    return grade_subjective_question(request)


def grade_programming_question(
    question: str,
    answer: str,
    reference_answer: str,
    test_cases: Optional[List[Dict[str, Any]]] = None,
    scoring_points: Optional[List[str]] = None,
) -> AIGradingResult:
    """
    评分主观编程题

    Args:
        question: 题目内容
        answer: 学生代码
        reference_answer: 参考代码
        test_cases: 测试用例列表
        scoring_points: 评分要点列表（可选）

    Returns:
        AIGradingResult: 评分结果
    """
    request = AIGradingRequest(
        question_type="programming",
        question=question,
        answer=answer,
        reference_answer=reference_answer,
        test_cases=test_cases,
        scoring_points=scoring_points,
    )
    return grade_subjective_question(request)


# 导出的便捷函数
__all__ = [
    "get_grader",
    "AIGradingRequest",
    "AIGradingResult",
    "grade_subjective_question",
    "grade_description_question",
    "grade_programming_question",
]