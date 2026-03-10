"""
算法复杂度分析器

分析时间/空间复杂度。
"""

import ast
from dataclasses import dataclass
from typing import List


@dataclass
class ComplexityInfo:
    """复杂度分析结果"""

    time_complexity: str  # 时间复杂度描述
    space_complexity: str  # 空间复杂度描述
    has_recursion: bool  # 是否有递归
    recursion_depth: int  # 递归深度
    loop_nesting: int  # 循环嵌套深度
    score: int  # 复杂度评分（0-100）


class ComplexityAnalyzer:
    """
    算法复杂度分析器

    基于AST分析循环嵌套、递归深度等，评估算法复杂度。
    """

    def analyze(self, code: str, ast_result) -> ComplexityInfo:
        """
        分析代码的算法复杂度

        Args:
            code: Python代码字符串
            ast_result: AST分析结果

        Returns:
            ComplexityInfo: 复杂度信息
        """
        try:
            tree = ast.parse(code)
        except SyntaxError:
            return ComplexityInfo(
                time_complexity="未知",
                space_complexity="未知",
                has_recursion=False,
                recursion_depth=0,
                loop_nesting=0,
                score=0,
            )

        analyzer = _ComplexityVisitor()
        analyzer.visit(tree)

        # 估算时间复杂度
        time_complexity = self._estimate_time_complexity(
            analyzer.loop_nesting, analyzer.has_recursion
        )

        # 估算空间复杂度
        space_complexity = self._estimate_space_complexity(
            analyzer.has_recursion, analyzer.uses_large_data_structures
        )

        # 计算评分
        score = self._calculate_complexity_score(
            analyzer.loop_nesting,
            analyzer.recursion_depth,
            analyzer.has_recursion,
        )

        return ComplexityInfo(
            time_complexity=time_complexity,
            space_complexity=space_complexity,
            has_recursion=analyzer.has_recursion,
            recursion_depth=analyzer.recursion_depth,
            loop_nesting=analyzer.loop_nesting,
            score=score,
        )

    def _estimate_time_complexity(
        self, loop_nesting: int, has_recursion: bool
    ) -> str:
        """估算时间复杂度"""
        if has_recursion:
            if loop_nesting > 0:
                return "O(n^k * 递归) - 可能较慢"
            return "O(递归深度)"

        if loop_nesting == 0:
            return "O(1) 或 O(n)"
        elif loop_nesting == 1:
            return "O(n)"
        elif loop_nesting == 2:
            return "O(n²)"
        elif loop_nesting == 3:
            return "O(n³)"
        else:
            return f"O(n^{loop_nesting}) - 可能过慢"

    def _estimate_space_complexity(
        self, has_recursion: bool, uses_large_structures: bool
    ) -> str:
        """估算空间复杂度"""
        if has_recursion:
            return "O(递归深度) - 栈空间"
        if uses_large_structures:
            return "O(n) 或更高"
        return "O(1) 或 O(n)"

    def _calculate_complexity_score(
        self, loop_nesting: int, recursion_depth: int, has_recursion: bool
    ) -> int:
        """
        计算复杂度评分

        评分标准：
        - 嵌套层数越少越好
        - 递归深度越浅越好
        - 有适当的优化空间
        """
        score = 100

        # 循环嵌套扣分
        if loop_nesting > 2:
            score -= (loop_nesting - 2) * 15

        # 递归扣分
        if has_recursion and recursion_depth > 1:
            score -= (recursion_depth - 1) * 10

        return max(0, min(100, score))


class _ComplexityVisitor(ast.NodeVisitor):
    """AST访问器，收集复杂度信息"""

    def __init__(self):
        self.loop_nesting = 0  # 当前循环嵌套深度
        self.max_loop_nesting = 0  # 最大循环嵌套深度
        self.has_recursion = False  # 是否有递归
        self.recursion_depth = 0  # 递归深度
        self.function_calls = set()  # 函数调用集合
        self.function_names = set()  # 定义的函数名集合
        self.uses_large_data_structures = False  # 是否使用大型数据结构

    def visit_For(self, node: ast.For) -> None:
        """访问for循环"""
        self.loop_nesting += 1
        self.max_loop_nesting = max(self.max_loop_nesting, self.loop_nesting)
        self.generic_visit(node)
        self.loop_nesting -= 1

    def visit_While(self, node: ast.While) -> None:
        """访问while循环"""
        self.loop_nesting += 1
        self.max_loop_nesting = max(self.max_loop_nesting, self.loop_nesting)
        self.generic_visit(node)
        self.loop_nesting -= 1

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        """访问函数定义"""
        self.function_names.add(node.name)
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:
        """访问函数调用"""
        if isinstance(node.func, ast.Name):
            self.function_calls.add(node.func.id)
        self.generic_visit(node)

    def finalize(self) -> None:
        """完成分析后处理"""
        # 检查是否有递归（函数调用了自己）
        recursive_calls = self.function_calls & self.function_names
        self.has_recursion = len(recursive_calls) > 0

        # 简单估算递归深度（实际需要更复杂的分析）
        if self.has_recursion:
            self.recursion_depth = min(3, self.max_loop_nesting + 1)
