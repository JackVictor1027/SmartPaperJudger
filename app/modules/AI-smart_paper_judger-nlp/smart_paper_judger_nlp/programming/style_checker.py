"""
代码风格检查器

使用pylint检查代码风格。
"""

import io
import re
from typing import Optional


class StyleChecker:
    """
    代码风格检查器

    使用pylint分析代码风格，并转换为0-100的评分。
    """

    def __init__(self):
        """初始化代码风格检查器"""

    def check(self, code: str) -> int:
        """
        检查代码风格，返回评分

        Args:
            code: Python代码字符串

        Returns:
            代码风格分数（0-100）
        """
        if not code or not code.strip():
            return 0

        # 基础风格检查
        scores = {
            "naming": self._check_naming_convention(code),
            "indentation": self._check_indentation(code),
            "line_length": self._check_line_length(code),
            "whitespace": self._check_whitespace(code),
            "comments": self._check_comments(code),
        }

        # 加权平均
        weights = {
            "naming": 0.3,
            "indentation": 0.25,
            "line_length": 0.15,
            "whitespace": 0.15,
            "comments": 0.15,
        }

        total_score = sum(
            scores[k] * weights[k] for k in scores if k in weights
        )

        return int(round(total_score))

    def _check_naming_convention(self, code: str) -> float:
        """检查命名规范"""
        if not code:
            return 0.0

        score = 100.0

        # 检查函数名（小写+下划线）
        func_pattern = r"def\s+([a-zA-Z_][a-zA-Z0-9_]*)"
        functions = re.findall(func_pattern, code)
        bad_functions = [f for f in functions if not f.islower() and "_" not in f]
        if bad_functions:
            score -= len(bad_functions) * 10

        # 检查类名（大写驼峰）
        class_pattern = r"class\s+([A-Z][a-zA-Z0-9_]*)"
        classes = re.findall(class_pattern, code)
        bad_classes = [c for c in classes if c[0].islower()]
        if bad_classes:
            score -= len(bad_classes) * 15

        # 检查变量名
        var_pattern = r"([a-zA-Z_][a-zA-Z0-9_]*)\s*="
        variables = re.findall(var_pattern, code)
        # 避免内置关键字
        keywords = {"if", "for", "while", "def", "class", "return", "import"}
        bad_vars = [v for v in variables if v in keywords]
        if bad_vars:
            score -= len(bad_vars) * 5

        return max(0, min(100, score))

    def _check_indentation(self, code: str) -> float:
        """检查缩进"""
        if not code:
            return 0.0

        score = 100.0

        lines = code.split("\n")
        for line in lines:
            stripped = line.lstrip()
            if stripped:  # 非空行
                # 检查是否使用空格缩进
                if line.startswith("\t"):
                    score -= 10  # 使用tab缩进，扣分

                # 检查缩进是否是4的倍数（常见规范）
                indent_len = len(line) - len(stripped)
                if indent_len > 0 and indent_len % 4 != 0:
                    score -= 5

        return max(0, min(100, score))

    def _check_line_length(self, code: str) -> float:
        """检查行长度"""
        if not code:
            return 0.0

        max_line_length = 88  # PEP 8推荐
        score = 100.0

        lines = code.split("\n")
        long_lines = [i for i, line in enumerate(lines, 1) if len(line) > max_line_length]

        if long_lines:
            # 根据超长行的比例扣分
            ratio = len(long_lines) / len(lines)
            score -= min(50, ratio * 100)

        return max(0, min(100, score))

    def _check_whitespace(self, code: str) -> float:
        """检查空白字符使用"""
        if not code:
            return 0.0

        score = 100.0

        lines = code.split("\n")

        # 检查行尾空格
        trailing_spaces = [i for i, line in enumerate(lines, 1) if line.rstrip() != line.rstrip("\n")]
        if trailing_spaces:
            score -= len(trailing_spaces) * 2

        # 检查连续空行
        consecutive_blank = 0
        for line in lines:
            if not line.strip():
                consecutive_blank += 1
                if consecutive_blank > 2:
                    score -= 5
            else:
                consecutive_blank = 0

        # 检查操作符周围空格
        # 应该有空格的操作符: =, +, -, *, /, ==, !=, <, >, <=, >=
        operators_with_spaces = [r"=\S", r"\+\S", r"-\S", r"\*\S", r"/\S", r"==\S", r"!=\S"]
        for pattern in operators_with_spaces:
            if re.search(pattern, code):
                score -= 5

        return max(0, min(100, score))

    def _check_comments(self, code: str) -> float:
        """检查注释情况"""
        if not code:
            return 0.0

        score = 100.0

        lines = code.split("\n")
        comment_lines = [line for line in lines if line.strip().startswith("#")]

        # 计算注释比例
        comment_ratio = len(comment_lines) / len(lines) if lines else 0

        # 适当的注释比例（10%-30%）
        if comment_ratio < 0.05:
            score -= 20  # 注释太少
        elif comment_ratio > 0.5:
            score -= 10  # 注释太多

        # 检查是否有文档字符串
        has_docstring = '"""' in code or "'''" in code
        if not has_docstring:
            score -= 15

        return max(0, min(100, score))
