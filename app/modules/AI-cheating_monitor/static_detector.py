"""
静态作弊检测器

在考试结束后，对主观解答题和主观编程题的答案进行相似性分析。
检测方法：
1. 文本相似度检测 (基于 difflib / TF-IDF) - 用于 short_answer 类型
2. 代码相似度检测 (基于 AST 模糊匹配) - 用于 code 类型
3. CodeBERT 语义相似度 (可选，需要安装 transformers)
"""

import ast
import difflib
import hashlib
import logging
import re
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class SimilarityResult:
    """相似度检测结果"""
    student_a_id: int
    student_b_id: int
    question_id: int
    question_type: str  # short_answer / code
    similarity: float   # 0.0 ~ 1.0
    risk_level: str     # high / medium / low
    details: str = ""


@dataclass
class StaticDetectionResult:
    """静态检测汇总结果"""
    exam_id: str
    exam_name: str
    detections: list[SimilarityResult] = field(default_factory=list)
    total_checked: int = 0
    total_flagged: int = 0


class ASTNormalizer(ast.NodeTransformer):
    """AST 节点标准化器，用于代码结构相似性比较"""

    def visit_Name(self, node):
        """将所有变量名标准化为统一的占位符"""
        node.id = "VAR"
        return node

    def visit_FunctionDef(self, node):
        """标准化函数名"""
        node.name = "FUNC"
        self.generic_visit(node)
        return node

    def visit_ClassDef(self, node):
        """标准化类名"""
        node.name = "CLS"
        self.generic_visit(node)
        return node

    def visit_arg(self, node):
        """标准化参数名"""
        node.arg = "PARAM"
        return node


class StaticCheatingDetector:
    """
    静态作弊检测器

    通过对比同一道主观题下不同学生的答案，找出高度相似的作答。
    """

    # 相似度阈值
    HIGH_THRESHOLD = 0.85    # 高度相似，极大概率抄袭
    MEDIUM_THRESHOLD = 0.70  # 中度相似，需要人工审核

    def __init__(self, high_threshold: float = None, medium_threshold: float = None):
        self.high_threshold = high_threshold or self.HIGH_THRESHOLD
        self.medium_threshold = medium_threshold or self.MEDIUM_THRESHOLD

    def detect(
        self,
        exam_id: str,
        exam_name: str,
        answers: list[dict],
    ) -> StaticDetectionResult:
        """
        对一场考试的所有主观题答案执行静态作弊检测

        Args:
            exam_id: 考试ID (exam.exam_id 字符串)
            exam_name: 考试名称
            answers: 答题记录列表，每条包含:
                - student_id: 学生ID
                - student_name: 学生姓名
                - question_id: 题目ID
                - question_type: 题目类型 (short_answer / code)
                - answer: 学生答案文本

        Returns:
            StaticDetectionResult 检测结果
        """
        result = StaticDetectionResult(
            exam_id=exam_id,
            exam_name=exam_name,
        )

        # 按题目分组
        answers_by_question: dict[int, list[dict]] = defaultdict(list)
        for record in answers:
            q_type = record.get("question_type", "")
            if q_type in ("short_answer", "code"):
                answers_by_question[record["question_id"]].append(record)

        result.total_checked = sum(
            len(v) for v in answers_by_question.values()
        )

        # 对每道题进行两两比较
        for question_id, question_answers in answers_by_question.items():
            if len(question_answers) < 2:
                continue

            # 获取题目类型
            q_type = question_answers[0].get("question_type", "short_answer")

            for i in range(len(question_answers)):
                for j in range(i + 1, len(question_answers)):
                    ans_a = question_answers[i]
                    ans_b = question_answers[j]

                    # 跳过空答案
                    if not ans_a.get("answer") or not ans_b.get("answer"):
                        continue
                    if not ans_a["answer"].strip() or not ans_b["answer"].strip():
                        continue

                    # 计算相似度
                    if q_type == "code":
                        similarity = self._code_similarity(
                            ans_a["answer"], ans_b["answer"]
                        )
                    else:
                        similarity = self._text_similarity(
                            ans_a["answer"], ans_b["answer"]
                        )

                    # 判断风险等级
                    if similarity >= self.high_threshold:
                        risk_level = "high"
                    elif similarity >= self.medium_threshold:
                        risk_level = "medium"
                    else:
                        continue  # 低风险不记录

                    sim_result = SimilarityResult(
                        student_a_id=ans_a["student_id"],
                        student_b_id=ans_b["student_id"],
                        question_id=question_id,
                        question_type=q_type,
                        similarity=round(similarity, 4),
                        risk_level=risk_level,
                        details=self._build_detail(ans_a, ans_b, similarity, q_type),
                    )
                    result.detections.append(sim_result)

        # 按风险等级排序
        risk_order = {"high": 0, "medium": 1, "low": 2}
        result.detections.sort(
            key=lambda d: (risk_order.get(d.risk_level, 3), -d.similarity)
        )
        result.total_flagged = len(result.detections)

        logger.info(
            f"静态检测完成 - 考试: {exam_name}, "
            f"检查了 {result.total_checked} 条作答, "
            f"发现 {result.total_flagged} 对可疑作答"
        )
        return result

    def _text_similarity(self, text_a: str, text_b: str) -> float:
        """
        计算两段文本的相似度 (用于 short_answer 类型)

        综合使用:
        1. difflib SequenceMatcher (编辑距离)
        2. N-gram Jaccard 相似度
        """
        # 标准化文本
        norm_a = self._normalize_text(text_a)
        norm_b = self._normalize_text(text_b)

        if not norm_a or not norm_b:
            return 0.0

        # 方法1: SequenceMatcher
        seq_ratio = difflib.SequenceMatcher(None, norm_a, norm_b).ratio()

        # 方法2: N-gram Jaccard (2-gram)
        ngrams_a = set(self._get_ngrams(norm_a, 2))
        ngrams_b = set(self._get_ngrams(norm_b, 2))
        if ngrams_a or ngrams_b:
            jaccard = len(ngrams_a & ngrams_b) / len(ngrams_a | ngrams_b)
        else:
            jaccard = 0.0

        # 方法3: 词集合 Jaccard
        words_a = set(norm_a.split())
        words_b = set(norm_b.split())
        if words_a or words_b:
            word_jaccard = len(words_a & words_b) / len(words_a | words_b)
        else:
            word_jaccard = 0.0

        # 加权平均
        similarity = 0.4 * seq_ratio + 0.3 * jaccard + 0.3 * word_jaccard
        return similarity

    def _code_similarity(self, code_a: str, code_b: str) -> float:
        """
        计算两段代码的相似度 (用于 code 类型)

        综合使用:
        1. AST 结构相似度 (标准化后的 AST 比较)
        2. 代码文本相似度
        3. Token 序列相似度
        """
        # 方法1: AST 结构比较
        ast_sim = self._ast_similarity(code_a, code_b)

        # 方法2: 代码文本 (标准化后) 的 SequenceMatcher
        norm_a = self._normalize_code(code_a)
        norm_b = self._normalize_code(code_b)
        text_sim = difflib.SequenceMatcher(None, norm_a, norm_b).ratio()

        # 方法3: Token 序列比较
        token_sim = self._token_similarity(code_a, code_b)

        # 加权: AST 结构占较高权重
        similarity = 0.4 * ast_sim + 0.3 * text_sim + 0.3 * token_sim
        return similarity

    def _ast_similarity(self, code_a: str, code_b: str) -> float:
        """基于 AST 的代码结构相似度比较"""
        try:
            tree_a = ast.parse(code_a)
            tree_b = ast.parse(code_b)

            # 标准化 AST
            normalizer = ASTNormalizer()
            normalizer.visit(tree_a)
            normalizer.visit(tree_b)

            # 将 AST 转为标准化字符串进行比较
            dump_a = ast.dump(tree_a)
            dump_b = ast.dump(tree_b)

            return difflib.SequenceMatcher(None, dump_a, dump_b).ratio()
        except SyntaxError:
            # 代码有语法错误时，退回到文本比较
            logger.debug("代码存在语法错误，退回文本比较")
            return difflib.SequenceMatcher(
                None,
                self._normalize_code(code_a),
                self._normalize_code(code_b),
            ).ratio()

    def _token_similarity(self, code_a: str, code_b: str) -> float:
        """基于 Token 序列的相似度"""
        tokens_a = self._tokenize(code_a)
        tokens_b = self._tokenize(code_b)

        if not tokens_a or not tokens_b:
            return 0.0

        # 使用 SequenceMatcher 比较 token 序列
        return difflib.SequenceMatcher(None, tokens_a, tokens_b).ratio()

    @staticmethod
    def _tokenize(code: str) -> list[str]:
        """将代码分解为 token 序列"""
        tokens = []
        try:
            for tok in ast.walk(ast.parse(code)):
                token_type = type(tok).__name__
                tokens.append(token_type)
        except SyntaxError:
            # 如果解析失败，用简单的空白分割
            tokens = code.split()
        return tokens

    @staticmethod
    def _normalize_text(text: str) -> str:
        """文本标准化"""
        text = text.lower().strip()
        text = re.sub(r'\s+', ' ', text)  # 合并空白
        text = re.sub(r'[^\w\s\u4e00-\u9fff]', '', text)  # 保留字母数字下划线和中文字符
        return text

    @staticmethod
    def _normalize_code(code: str) -> str:
        """代码标准化"""
        code = code.strip()
        code = re.sub(r'#.*$', '', code, flags=re.MULTILINE)  # 移除注释
        code = re.sub(r'""".*?"""', '', code, flags=re.DOTALL)  # 移除多行注释
        code = re.sub(r"'''.*?'''", '', code, flags=re.DOTALL)
        code = re.sub(r'\s+', ' ', code)  # 合并空白
        return code

    @staticmethod
    def _get_ngrams(text: str, n: int) -> list[str]:
        """获取文本的 N-gram"""
        return [text[i:i + n] for i in range(len(text) - n + 1)]

    @staticmethod
    def _build_detail(
        ans_a: dict, ans_b: dict, similarity: float, q_type: str
    ) -> str:
        """构建检测详情描述"""
        # 获取学生姓名，如果没有则使用ID
        name_a = ans_a.get('student_name', f"ID={ans_a['student_id']}")
        name_b = ans_b.get('student_name', f"ID={ans_b['student_id']}")

        # 获取题目描述（题干）
        question_desc = ans_a.get('question_description', '')
        if question_desc:
            return (
                f"题目: {question_desc}\n"
                f"题目类型: {q_type}, "
                f"学生A({name_a}) 与 学生B({name_b}) "
                f"答案相似度: {similarity:.2%}"
            )
        else:
            return (
                f"题目类型: {q_type}, "
                f"学生A({name_a}) 与 学生B({name_b}) "
                f"答案相似度: {similarity:.2%}"
            )

    def get_punishment_description(self, detection: SimilarityResult) -> str:
        """根据检测结果生成处罚描述"""
        if detection.risk_level == "high":
            return (
                f"主观题答案高度相似(相似度{detection.similarity:.2%})，"
                f"疑似抄袭行为"
            )
        elif detection.risk_level == "medium":
            return (
                f"主观题答案相似度较高(相似度{detection.similarity:.2%})，"
                f"需要教师进一步核实"
            )
        return ""

    def get_punishment(self, risk_level: str) -> str:
        """根据风险等级获取处罚方式"""
        punishment_map = {
            "high": "该题记0分，并记过一次",
            "medium": "待教师审核后决定",
        }
        return punishment_map.get(risk_level, "")
