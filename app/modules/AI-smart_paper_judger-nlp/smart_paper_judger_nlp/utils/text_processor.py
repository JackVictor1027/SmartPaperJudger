"""
文本处理工具

包含文本预处理、分词等功能。
"""

import re
import string
from typing import List

import jieba


class TextProcessor:
    """文本处理工具类"""

    def __init__(self):
        """初始化文本处理器"""
        # 标点符号集合
        self.punctuation = string.punctuation + "，。！？；：""''（）【】《》、"

    def clean_text(self, text: str) -> str:
        """
        清洗文本

        Args:
            text: 输入文本

        Returns:
            清洗后的文本
        """
        if not text:
            return ""

        # 去除多余空格
        text = re.sub(r"\s+", " ", text)

        # 去除特殊字符（保留中文、英文、数字和基本标点）
        text = re.sub(r"[^\u4e00-\u9fa5a-zA-Z0-9\s，。！？；：、\.\,\!\?\;\:]", "", text)

        return text.strip()

    def tokenize(self, text: str) -> List[str]:
        """
        中文分词

        Args:
            text: 输入文本

        Returns:
            分词结果列表
        """
        if not text:
            return []

        # 使用jieba分词
        words = jieba.lcut(text)

        # 过滤停用词和标点
        stopwords = self._get_stopwords()
        filtered_words = [
            word for word in words if word not in stopwords and word.strip()
        ]

        return filtered_words

    def extract_keywords(self, text: str, top_k: int = 10) -> List[str]:
        """
        提取关键词

        Args:
            text: 输入文本
            top_k: 返回前k个关键词

        Returns:
            关键词列表
        """
        words = self.tokenize(text)

        # 简单的词频统计
        word_freq = {}
        for word in words:
            if len(word) > 1:  # 过滤单字
                word_freq[word] = word_freq.get(word, 0) + 1

        # 按频率排序
        sorted_words = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)

        return [word for word, _ in sorted_words[:top_k]]

    def count_words(self, text: str) -> int:
        """
        统计字数

        Args:
            text: 输入文本

        Returns:
            字数（中文字符+英文单词数）
        """
        if not text:
            return 0

        # 统计中文字符
        chinese_chars = len(re.findall(r"[\u4e00-\u9fa5]", text))

        # 统计英文单词
        english_words = len(re.findall(r"\b[a-zA-Z]+\b", text))

        return chinese_chars + english_words

    def count_sentences(self, text: str) -> int:
        """
        统计句子数量

        Args:
            text: 输入文本

        Returns:
            句子数量
        """
        if not text:
            return 0

        # 按句号、问号、感叹号分割
        sentences = re.split(r"[。！？.!?]", text)
        return len([s for s in sentences if s.strip()])

    def _get_stopwords(self) -> set:
        """获取停用词集合"""
        # 基础停用词
        return {
            "的", "了", "在", "是", "我", "有", "和", "就", "不", "人",
            "都", "一", "一个", "上", "也", "很", "到", "说", "要", "去",
            "你", "会", "着", "没有", "看", "好", "自己", "这", "那", "里",
            "啊", "吗", "呢", "吧", "哦", "呀", "啦", "着", "过",
        }
