"""
语言表达质量检查器

检查中文语法、逻辑通顺性、连贯性。
"""

import re
from typing import List


class LanguageChecker:
    """
    语言表达质量检查器

    从以下几个方面检查中文文本质量：
    1. 标点符号使用
    2. 句子长度合理性
    3. 段落结构
    4. 基础语法规范
    """

    # 中文标点符号
    CHINESE_PUNCTUATION = "，。！？；：""''（）【】《》、"

    def __init__(self):
        """初始化语言检查器"""
        # 常见的语法错误模式
        self.error_patterns = {
            "multiple_commas": r",{2,}",  # 多个连续逗号
            "multiple_periods": r"\.{2,}",  # 多个连续句号
            "space_before_punctuation": r"\s+([，。！？；：])",  # 标点前有空格
        }

    def check(self, text: str) -> int:
        """
        检查语言质量，返回0-100分数

        Args:
            text: 待检查的文本

        Returns:
            语言质量分数（0-100）
        """
        if not text or not text.strip():
            return 0

        scores = {
            "punctuation": self._check_punctuation(text),
            "sentence_length": self._check_sentence_length(text),
            "structure": self._check_structure(text),
            "basic_grammar": self._check_basic_grammar(text),
        }

        # 加权平均
        weights = {
            "punctuation": 0.25,
            "sentence_length": 0.25,
            "structure": 0.25,
            "basic_grammar": 0.25,
        }

        total_score = sum(
            scores[k] * weights[k] for k in scores if k in weights
        )

        return int(round(total_score))

    def _check_punctuation(self, text: str) -> float:
        """检查标点符号使用"""
        if not text:
            return 0.0

        score = 100.0

        # 检查是否有标点符号
        has_chinese_punct = any(p in text for p in self.CHINESE_PUNCTUATION)
        if not has_chinese_punct:
            # 没有中文标点，扣分
            score -= 30

        # 检查标点符号前后是否有不恰当的空格
        # 中文标点前不应该有空格
        for punct in "，。！？；：":
            if f" {punct}" in text:
                score -= 5

        # 检查是否有英文标点混用
        english_comma_count = text.count(",")
        english_period_count = text.count(".")
        if english_comma_count > len(text) * 0.1:  # 英文逗号过多
            score -= 20

        return max(0, min(100, score))

    def _check_sentence_length(self, text: str) -> float:
        """检查句子长度合理性"""
        if not text:
            return 0.0

        # 按句号、问号、感叹号分割句子
        sentences = re.split(r"[。！？]", text)
        sentences = [s.strip() for s in sentences if s.strip()]

        if not sentences:
            return 50.0

        score = 100.0

        # 计算平均句子长度
        avg_length = sum(len(s) for s in sentences) / len(sentences)

        # 句子过短（少于10字）
        short_ratio = sum(1 for s in sentences if len(s) < 10) / len(sentences)
        if short_ratio > 0.5:
            score -= 30 * short_ratio

        # 句子过长（超过200字）
        long_ratio = sum(1 for s in sentences if len(s) > 200) / len(sentences)
        if long_ratio > 0.3:
            score -= 20 * long_ratio

        return max(0, min(100, score))

    def _check_structure(self, text: str) -> float:
        """检查文本结构"""
        if not text:
            return 0.0

        score = 100.0

        # 检查是否有明显的段落结构
        lines = text.strip().split("\n")
        if len(lines) > 1:
            # 有多行，检查是否合理
            avg_line_length = sum(len(line) for line in lines) / len(lines)
            if avg_line_length < 10:  # 每行太短
                score -= 20

        # 检查开头和结尾
        text = text.strip()
        if text:
            # 不应该以标点符号开头
            if text[0] in "，。！？；：、,.?!;:":
                score -= 10

            # 应该以句号结尾
            if not text[-1] in "。！？.":
                score -= 10

        return max(0, min(100, score))

    def _check_basic_grammar(self, text: str) -> float:
        """检查基础语法"""
        if not text:
            return 0.0

        score = 100.0

        # 检查常见的语法错误模式
        for pattern_name, pattern in self.error_patterns.items():
            matches = re.findall(pattern, text)
            if matches:
                # 每发现一个错误扣分
                score -= min(20, len(matches) * 5)

        # 检查是否有重复的词（简单的查重）
        words = re.findall(r"[\u4e00-\u9fa5]+", text)
        if words:
            # 检查连续重复的词
            for i in range(len(words) - 1):
                if words[i] == words[i + 1]:
                    score -= 10
                    break

        return max(0, min(100, score))
