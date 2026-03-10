"""
抽象语法树分析器

静态分析代码结构、潜在问题。
"""

import ast
from dataclasses import dataclass
from typing import Any, List


@dataclass
class ASTAnalysis:
    """AST分析结果"""

    function_count: int  # 函数数量
    class_count: int  # 类数量
    import_count: int  # 导入数量
    has_main: bool  # 是否有main函数
    max_nesting_depth: int  # 最大嵌套深度
    function_names: List[str]  # 函数名列表
    line_count: int  # 代码行数
    has_docstrings: bool  # 是否有文档字符串
    issues: List[str]  # 发现的问题列表


class ASTAnalyzer:
    """
    抽象语法树分析器

    分析Python代码的结构、复杂度和潜在问题。
    """

    def analyze(self, code: str) -> ASTAnalysis:
        """
        分析代码AST，返回结构信息

        Args:
            code: Python代码字符串

        Returns:
            ASTAnalysis: 分析结果
        """
        try:
            tree = ast.parse(code)
        except SyntaxError as e:
            # 代码有语法错误，返回默认值
            return ASTAnalysis(
                function_count=0,
                class_count=0,
                import_count=0,
                has_main=False,
                max_nesting_depth=0,
                function_names=[],
                line_count=code.count("\n") + 1,
                has_docstrings=False,
                issues=[f"语法错误: {e.msg}"],
            )

        # 分析代码结构
        analyzer = _CodeAnalyzer()
        analyzer.visit(tree)

        return ASTAnalysis(
            function_count=analyzer.function_count,
            class_count=analyzer.class_count,
            import_count=analyzer.import_count,
            has_main=analyzer.has_main,
            max_nesting_depth=analyzer.max_nesting_depth,
            function_names=analyzer.function_names,
            line_count=code.count("\n") + 1,
            has_docstrings=analyzer.has_docstrings,
            issues=analyzer.issues,
        )


class _CodeAnalyzer(ast.NodeVisitor):
    """AST访问器，收集代码信息"""

    def __init__(self):
        self.function_count = 0
        self.class_count = 0
        self.import_count = 0
        self.has_main = False
        self.max_nesting_depth = 0
        self.function_names: List[str] = []
        self.has_docstrings = False
        self.issues: List[str] = []
        self._current_nesting_depth = 0

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        """访问函数定义"""
        self.function_count += 1
        self.function_names.append(node.name)

        if node.name == "main":
            self.has_main = True

        # 检查函数是否有文档字符串
        docstring = ast.get_docstring(node)
        if docstring:
            self.has_docstrings = True

        # 检查函数名是否符合规范（小写+下划线）
        if not node.name.islower() and "_" not in node.name:
            self.issues.append(
                f"函数名 '{node.name}' 不符合命名规范（应为小写+下划线）"
            )

        # 检查函数是否过长
        if hasattr(node, "end_lineno") and node.end_lineno:
            func_lines = node.end_lineno - node.lineno
            if func_lines > 50:
                self.issues.append(f"函数 '{node.name}' 过长（{func_lines}行）")

        self._visit_with_nesting(node)

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        """访问类定义"""
        self.class_count += 1

        # 检查类名是否符合规范（大写驼峰）
        if not node.name[0].isupper():
            self.issues.append(
                f"类名 '{node.name}' 不符合命名规范（应为大写驼峰）"
            )

        self._visit_with_nesting(node)

    def visit_Import(self, node: ast.Import) -> None:
        """访问导入语句"""
        self.import_count += 1

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        """访问from导入语句"""
        self.import_count += 1

    def visit_For(self, node: ast.For) -> None:
        """访问for循环"""
        self._current_nesting_depth += 1
        self.max_nesting_depth = max(
            self.max_nesting_depth, self._current_nesting_depth
        )
        self.generic_visit(node)
        self._current_nesting_depth -= 1

    def visit_While(self, node: ast.While) -> None:
        """访问while循环"""
        self._current_nesting_depth += 1
        self.max_nesting_depth = max(
            self.max_nesting_depth, self._current_nesting_depth
        )
        self.generic_visit(node)
        self._current_nesting_depth -= 1

    def visit_If(self, node: ast.If) -> None:
        """访问if语句"""
        self._current_nesting_depth += 1
        self.max_nesting_depth = max(
            self.max_nesting_depth, self._current_nesting_depth
        )
        self.generic_visit(node)
        self._current_nesting_depth -= 1

    def _visit_with_nesting(self, node: ast.AST) -> None:
        """带嵌套深度计数的访问"""
        self._current_nesting_depth += 1
        self.generic_visit(node)
        self._current_nesting_depth -= 1
