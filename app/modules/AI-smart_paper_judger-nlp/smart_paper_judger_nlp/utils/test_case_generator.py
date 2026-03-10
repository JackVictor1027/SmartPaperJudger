"""
测试用例生成器

基于参考答案自动生成测试用例。
"""

import ast
import re
from typing import Any, List, Optional

from smart_paper_judger_nlp.core.schemas import TestCase


class TestCaseGenerator:
    """
    测试用例生成器

    根据参考答案自动生成测试用例。
    """

    def __init__(self):
        """初始化测试用例生成器"""

    def generate(
        self, reference_answer: str, question: str = ""
    ) -> List[TestCase]:
        """
        生成测试用例

        Args:
            reference_answer: 参考答案代码
            question: 题目描述

        Returns:
            测试用例列表
        """
        test_cases: List[TestCase] = []

        # 1. 尝试从参考答案中提取示例
        test_cases.extend(self._extract_from_reference(reference_answer))

        # 2. 根据函数签名生成基础测试用例
        test_cases.extend(self._generate_from_function_signature(reference_answer))

        # 3. 根据题目描述生成测试用例（如果有）
        if question:
            test_cases.extend(self._generate_from_question(question, reference_answer))

        # 去重
        seen = set()
        unique_cases = []
        for case in test_cases:
            case_key = (tuple(case.input), case.expected)
            if case_key not in seen:
                seen.add(case_key)
                unique_cases.append(case)

        return unique_cases[:10]  # 最多返回10个测试用例

    def _extract_from_reference(self, reference: str) -> List[TestCase]:
        """从参考答案中提取测试用例"""
        test_cases: List[TestCase] = []

        # 查找示例调用（如 print(function(1, 2))）
        pattern = r"(\w+)\s*\(([^)]*)\)"
        matches = re.findall(pattern, reference)

        for func_name, args_str in matches:
            # 解析参数
            try:
                # 简单的参数解析（支持数字和字符串）
                args = self._parse_arguments(args_str)
                if args:
                    # 我们需要知道预期结果，但由于没有实际执行，先跳过
                    # 实际使用时可以考虑在沙箱中执行参考答案获取预期结果
                    pass
            except Exception:
                pass

        return test_cases

    def _generate_from_function_signature(self, reference: str) -> List[TestCase]:
        """根据函数签名生成测试用例"""
        test_cases: List[TestCase] = []

        try:
            tree = ast.parse(reference)

            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef):
                    # 获取函数参数
                    args = node.args.args
                    arg_count = len(args)

                    # 根据参数数量生成基础测试用例
                    if arg_count == 1:
                        test_cases.extend([
                            TestCase(input=[0], expected=None, description="边界测试0"),
                            TestCase(input=[1], expected=None, description="基础测试1"),
                            TestCase(input=[5], expected=None, description="基础测试5"),
                        ])
                    elif arg_count == 2:
                        test_cases.extend([
                            TestCase(input=[0, 0], expected=None, description="边界测试"),
                            TestCase(input=[1, 1], expected=None, description="基础测试"),
                        ])

                    break  # 只处理第一个函数
        except SyntaxError:
            pass

        return test_cases

    def _generate_from_question(
        self, question: str, reference: str
    ) -> List[TestCase]:
        """根据题目描述生成测试用例"""
        test_cases: List[TestCase] = []

        # 查找题目中的示例输入输出
        # 例如：输入: 5, 输出: 120
        input_pattern = r"输入[：:]\s*([^\s,]+(?:\s*,\s*[^\s,]+)*)"
        output_pattern = r"输出[：:]\s*([^\s,]+)"

        inputs = re.findall(input_pattern, question)
        outputs = re.findall(output_pattern, question)

        for i, (input_str, output_str) in enumerate(zip(inputs, outputs)):
            try:
                # 解析输入
                input_values = self._parse_input_string(input_str)
                # 解析输出
                expected_value = self._parse_value_string(output_str)

                if input_values is not None and expected_value is not None:
                    test_cases.append(
                        TestCase(
                            input=input_values,
                            expected=expected_value,
                            description=f"示例{i+1}",
                        )
                    )
            except Exception:
                pass

        return test_cases

    def _parse_arguments(self, args_str: str) -> List[Any]:
        """解析参数字符串"""
        if not args_str.strip():
            return []

        args = []
        for arg in args_str.split(","):
            arg = arg.strip()
            args.append(self._parse_value_string(arg))

        return args

    def _parse_input_string(self, input_str: str) -> List[Any] | None:
        """解析输入字符串"""
        try:
            # 尝试解析为列表
            values = []
            for item in input_str.split(","):
                item = item.strip()
                values.append(self._parse_value_string(item))
            return values
        except Exception:
            return None

    def _parse_value_string(self, value_str: str) -> Any:
        """解析单个值"""
        value_str = value_str.strip()

        # 尝试解析为整数
        try:
            return int(value_str)
        except ValueError:
            pass

        # 尝试解析为浮点数
        try:
            return float(value_str)
        except ValueError:
            pass

        # 尝试解析为字符串
        if value_str.startswith('"') or value_str.startswith("'"):
            return value_str[1:-1]

        # 返回原始字符串
        return value_str
