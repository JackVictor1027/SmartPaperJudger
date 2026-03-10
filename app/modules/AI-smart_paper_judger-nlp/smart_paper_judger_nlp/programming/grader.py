"""
主观编程题评分器

实现主观编程题的综合评分逻辑。
"""

from typing import Optional

from smart_paper_judger_nlp.config.settings import Settings
from smart_paper_judger_nlp.core.base import BaseGrader
from smart_paper_judger_nlp.core.schemas import ErrorInfo, GradingInput, GradingOutput
from smart_paper_judger_nlp.programming.ast_analyzer import ASTAnalyzer
from smart_paper_judger_nlp.programming.code_executor import CodeExecutor, ExecResult
from smart_paper_judger_nlp.programming.complexity import ComplexityAnalyzer
from smart_paper_judger_nlp.programming.style_checker import StyleChecker


class ProgrammingGrader(BaseGrader):
    """
    主观编程题评分器

    使用静态分析和动态测试对Python代码进行综合评分。
    """

    def __init__(self, settings: Optional[Settings] = None):
        """
        初始化主观编程题评分器

        Args:
            settings: 配置对象
        """
        self.settings = settings or Settings()

        # 初始化各分析器
        self.ast_analyzer = ASTAnalyzer()
        self.executor = CodeExecutor()
        self.style_checker = StyleChecker()
        self.complexity_analyzer = ComplexityAnalyzer()

    def grade(self, input_data: GradingInput) -> GradingOutput:
        """
        执行主观编程题评分

        Args:
            input_data: 评分输入数据

        Returns:
            GradingOutput: 评分输出结果
        """
        # 1. 检查是否是Python代码
        if not self._is_python_code(input_data.answer):
            return GradingOutput(
                success=True,
                point=0,
                review="当前只支持Python代码，请检查提交的语言类型。",
            )

        # 2. 尝试执行代码
        test_cases = input_data.test_cases or []
        exec_result = self.executor.execute(input_data.answer, test_cases)

        # 3. 根据执行结果分支处理
        if exec_result.success:
            # 代码可运行，综合评分
            return self._grade_success(input_data, exec_result)
        else:
            # 代码无法运行，返回错误信息
            return self._grade_failure(exec_result)

    def _is_python_code(self, code: str) -> bool:
        """
        检查是否是Python代码

        Args:
            code: 代码字符串

        Returns:
            是否是Python代码
        """
        # 简单检查：是否有Python关键字
        python_keywords = ["def ", "class ", "import ", "if ", "for ", "while "]
        return any(keyword in code for keyword in python_keywords)

    def _grade_success(
        self, input_data: GradingInput, exec_result: ExecResult
    ) -> GradingOutput:
        """
        对成功运行的代码进行评分

        Args:
            input_data: 输入数据
            exec_result: 执行结果

        Returns:
            评分输出
        """
        # 1. 功能正确性评分
        functionality_score = self._score_functionality(exec_result, input_data)

        # 2. 静态分析
        ast_result = self.ast_analyzer.analyze(input_data.answer)
        style_score = self.style_checker.check(input_data.answer)
        complexity_result = self.complexity_analyzer.analyze(
            input_data.answer, ast_result
        )

        # 3. 计算各维度分数
        scores = {
            "functionality": functionality_score,
            "style": style_score,
            "structure": self._score_structure(ast_result),
            "complexity": complexity_result.score,
        }

        # 4. 加权计算总分
        weights = self.settings.PROGRAMMING_WEIGHTS
        total_score = sum(
            scores[key] * weights.get(key, 0)
            for key in scores
            if key in weights
        )

        # 5. 生成评语
        review = self._generate_review(scores, int(round(total_score)), ast_result)

        return GradingOutput(
            success=True,
            point=int(round(total_score)),
            review=review,
        )

    def _grade_failure(self, exec_result: ExecResult) -> GradingOutput:
        """
        对执行失败的代码返回错误分析

        Args:
            exec_result: 执行结果

        Returns:
            评分输出
        """
        # 生成纠正建议
        suggestion = self._generate_error_suggestion(exec_result)

        return GradingOutput(
            success=True,
            point=0,
            review=f"代码执行失败：{exec_result.error_message}。{suggestion}",
            error_info=ErrorInfo(
                error_type=exec_result.error_type or "Unknown",
                error_message=exec_result.error_message,
                error_line=exec_result.error_line,
                suggestion=suggestion,
            ),
        )

    def _score_functionality(
        self, exec_result: ExecResult, input_data: GradingInput
    ) -> int:
        """计算功能正确性分数"""
        if not input_data.test_cases:
            return 70  # 没有测试用例，给基础分

        if not exec_result.outputs:
            return 0

        # 比对输出结果
        correct_count = 0
        for i, test_case in enumerate(input_data.test_cases):
            if i < len(exec_result.outputs):
                if exec_result.outputs[i] == test_case.expected:
                    correct_count += 1

        # 计算正确率
        correctness = correct_count / len(input_data.test_cases)
        return int(round(correctness * 100))

    def _score_structure(self, ast_result) -> int:
        """计算代码结构分数"""
        score = 100

        # 检查是否有函数定义
        if ast_result.function_count == 0:
            score -= 30

        # 检查嵌套深度
        if ast_result.max_nesting_depth > 4:
            score -= (ast_result.max_nesting_depth - 4) * 10

        # 检查问题
        if ast_result.issues:
            score -= min(30, len(ast_result.issues) * 5)

        return max(0, min(100, score))

    def _generate_error_suggestion(self, exec_result: ExecResult) -> str:
        """生成错误纠正建议"""
        error_type = exec_result.error_type or ""

        if "SyntaxError" in error_type:
            return "请检查代码的语法，特别注意缩进、括号匹配和冒号的使用。"
        elif "NameError" in error_type:
            return "使用了未定义的变量或函数，请检查变量名是否正确。"
        elif "TypeError" in error_type:
            return "类型错误，请检查变量的数据类型和操作是否匹配。"
        elif "IndentationError" in error_type:
            return "缩进错误，Python要求使用一致的缩进（通常为4个空格）。"
        else:
            return "请仔细检查代码逻辑，参考错误信息进行调试。"

    def _generate_review(
        self, scores: dict, total_score: int, ast_result
    ) -> str:
        """生成评语"""
        reviews = []

        # 总体评价
        if total_score >= 90:
            reviews.append("代码运行正确，风格优秀！")
        elif total_score >= 80:
            reviews.append("代码运行正确，做得很好！")
        elif total_score >= 70:
            reviews.append("代码基本正确，还有优化空间。")
        elif total_score >= 60:
            reviews.append("代码可以运行，但需要改进。")
        else:
            reviews.append("代码需要进一步改进。")

        # 具体建议
        if scores["functionality"] < 70:
            reviews.append("部分测试用例未通过，请检查算法逻辑。")

        if scores["style"] < 70:
            reviews.append("代码风格有待提高，注意命名规范和缩进。")

        if scores["structure"] < 70:
            reviews.append("建议使用函数封装代码，提高可读性。")

        if ast_result.issues:
            reviews.append(f"发现以下问题：{', '.join(ast_result.issues[:2])}")

        return " ".join(reviews)
