"""
内容合规性检查器

检查内容是否符合法律法规和网络生态要求。
"""

import os
from pathlib import Path
from typing import List, Set


class ComplianceChecker:
    """
    内容合规性检查器

    检查文本中是否包含违法违规或不良内容。
    """

    # 基础违规类型（示例）
    VIOLATION_CATEGORIES = {
        "politics": "政治敏感",
        "violence": "暴力恐怖",
        "pornography": "色情低俗",
        "gambling": "赌博诈骗",
        "discrimination": "歧视偏见",
        "other": "其他违规",
    }

    def __init__(self, sensitive_words_file: str | None = None):
        """
        初始化合规性检查器

        Args:
            sensitive_words_file: 敏感词文件路径（可选）
        """
        self.sensitive_words: Set[str] = set()

        # 加载敏感词库（如果提供了文件）
        if sensitive_words_file and os.path.exists(sensitive_words_file):
            self._load_sensitive_words(sensitive_words_file)

        # 内置基础违规检测模式
        self._init_basic_patterns()

    def _load_sensitive_words(self, filepath: str) -> None:
        """
        从文件加载敏感词

        Args:
            filepath: 敏感词文件路径，每行一个词
        """
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                self.sensitive_words = {
                    line.strip() for line in f if line.strip()
                }
        except Exception as e:
            print(f"警告：加载敏感词文件失败: {e}")

    def _init_basic_patterns(self) -> None:
        """初始化基础违规检测模式"""
        # 这里可以添加一些基础的正则表达式模式
        # 例如：检测一些明显的不当内容模式
        self.basic_patterns = []

    def check(self, text: str) -> int:
        """
        检查内容合规性

        Args:
            text: 待检查的文本

        Returns:
            100表示合规，0表示不合规
        """
        if not text or not text.strip():
            return 100  # 空文本视为合规

        # 1. 敏感词检测
        if self._has_sensitive_words(text):
            return 0

        # 2. 基础违规模式检测
        if self._has_basic_violations(text):
            return 0

        # 3. 其他合规性检查（可扩展）
        # ...

        return 100

    def _has_sensitive_words(self, text: str) -> bool:
        """
        检查是否包含敏感词

        Args:
            text: 待检查的文本

        Returns:
            是否包含敏感词
        """
        if not self.sensitive_words:
            return False

        text_lower = text.lower()

        # 检查是否包含任何敏感词
        for word in self.sensitive_words:
            if word.lower() in text_lower:
                return True

        return False

    def _has_basic_violations(self, text: str) -> bool:
        """
        检查是否有基础违规内容

        Args:
            text: 待检查的文本

        Returns:
            是否有违规内容
        """
        # 这里可以实现更复杂的违规检测逻辑
        # 例如使用正则表达式检测特定模式

        # 当前实现：返回False，表示没有检测到违规
        # 实际使用时应该根据具体需求实现
        return False

    def get_violation_details(self, text: str) -> dict:
        """
        获取违规详情

        Args:
            text: 待检查的文本

        Returns:
            违规详情字典，包含违规类型和位置等信息
        """
        details = {
            "has_violation": False,
            "categories": [],
            "matched_words": [],
        }

        if self._has_sensitive_words(text):
            details["has_violation"] = True
            details["categories"].append("敏感词")

            # 找出匹配的敏感词
            text_lower = text.lower()
            for word in self.sensitive_words:
                if word.lower() in text_lower:
                    details["matched_words"].append(word)

        return details

    def add_sensitive_words(self, words: List[str]) -> None:
        """
        添加敏感词到词库

        Args:
            words: 要添加的敏感词列表
        """
        self.sensitive_words.update(words)

    def remove_sensitive_words(self, words: List[str]) -> None:
        """
        从词库中移除敏感词

        Args:
            words: 要移除的敏感词列表
        """
        for word in words:
            self.sensitive_words.discard(word)
