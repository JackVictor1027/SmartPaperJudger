"""
数据模型定义

使用Pydantic定义输入输出数据模型，确保类型安全和数据验证。
"""

from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field


class TestCase(BaseModel):
    """测试用例模型"""

    input: List[Any] = Field(description="测试用例输入参数列表")
    expected: Any = Field(description="预期输出结果")
    description: Optional[str] = Field(None, description="测试用例描述")


class ErrorInfo(BaseModel):
    """错误信息模型"""

    error_type: str = Field(description="错误类型")
    error_message: str = Field(description="错误消息")
    error_line: Optional[int] = Field(None, description="错误行号")
    suggestion: str = Field(description="纠正建议")


class GradingInput(BaseModel):
    """评分输入模型

    Attributes:
        type: 题型标识，"description"表示主观解答题，"programming"表示主观编程题
        question: 题干内容
        answer: 考生答案
        reference_answer: 参考答案
        scoring_points: 评分要点列表（可选）
        test_cases: 测试用例列表（仅编程题需要）
    """

    type: Literal["description", "programming"] = Field(
        description="题型标识：description(主观解答题) 或 programming(主观编程题)"
    )
    question: str = Field(min_length=1, description="题干内容")
    answer: str = Field(min_length=1, description="考生答案")
    reference_answer: str = Field(min_length=1, description="参考答案")
    scoring_points: List[str] = Field(
        default_factory=list, description="评分要点列表"
    )
    test_cases: Optional[List[TestCase]] = Field(
        None, description="测试用例列表（仅编程题需要）"
    )


class GradingOutput(BaseModel):
    """评分输出模型

    Attributes:
        success: 评分是否成功
        point: 总分（0-100）
        review: 评语点评
        details: 各维度详细得分（主观解答题）
        error_info: 错误信息（代码执行失败时）
    """

    success: bool = Field(description="评分是否成功")
    point: int = Field(ge=0, le=100, description="总分（0-100）")
    review: str = Field(description="评语点评")
    details: Optional[Dict[str, int]] = Field(
        None, description="各维度详细得分（主观解答题）"
    )
    error_info: Optional[ErrorInfo] = Field(
        None, description="错误信息（代码执行失败时）"
    )
