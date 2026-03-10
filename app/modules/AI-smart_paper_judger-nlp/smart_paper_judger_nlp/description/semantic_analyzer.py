"""
语义相似度分析器

使用BERT模型计算考生答案与参考答案的语义相似度。
"""

from typing import Optional

import torch
import torch.nn.functional as F
from transformers import AutoModel, AutoTokenizer


class SemanticAnalyzer:
    """
    语义相似度分析器

    使用BERT模型将文本编码为向量，然后计算余弦相似度。

    Attributes:
        model_path: BERT模型路径
        tokenizer: BERT分词器
        model: BERT模型
        device: 运行设备（CPU或GPU）
    """

    def __init__(self, model_path: str, device: Optional[str] = None):
        """
        初始化语义分析器

        Args:
            model_path: BERT模型路径或Hugging Face模型名称
            device: 运行设备，为None时自动选择
        """
        self.model_path = model_path

        # 自动选择设备
        if device is None:
            self.device = "cuda" if torch.cuda.is_available() else "cpu"
        else:
            self.device = device

        # 加载模型和分词器
        try:
            self.tokenizer = AutoTokenizer.from_pretrained(model_path)
            self.model = AutoModel.from_pretrained(model_path)
            self.model.to(self.device)
            self.model.eval()
        except Exception as e:
            raise RuntimeError(f"BERT模型加载失败: {e}") from e

    def _encode_text(self, text: str) -> torch.Tensor:
        """
        将文本编码为向量

        Args:
            text: 输入文本

        Returns:
            文本的向量表示（平均池化）
        """
        # 分词
        inputs = self.tokenizer(
            text,
            return_tensors="pt",
            truncation=True,
            max_length=512,
            padding=True,
        )

        # 移动到设备
        inputs = {k: v.to(self.device) for k, v in inputs.items()}

        # 获取模型输出
        with torch.no_grad():
            outputs = self.model(**inputs)

        # 使用平均池化获取句子表示
        # outputs.last_hidden_state: [batch_size, seq_len, hidden_size]
        # attention_mask: [batch_size, seq_len]
        attention_mask = inputs["attention_mask"]
        embeddings = outputs.last_hidden_state

        # 平均池化
        masked_embeddings = embeddings * attention_mask.unsqueeze(-1)
        sum_embeddings = masked_embeddings.sum(dim=1)
        sum_mask = attention_mask.sum(dim=1).unsqueeze(-1).clamp(min=1e-9)
        mean_embedding = sum_embeddings / sum_mask

        return mean_embedding

    def analyze(self, answer: str, reference: str) -> int:
        """
        分析两个文本的语义相似度

        Args:
            answer: 考生答案
            reference: 参考答案

        Returns:
            相似度分数（0-100）
        """
        # 空值处理
        if not answer or not reference:
            return 0

        # 编码文本
        answer_embedding = self._encode_text(answer)
        reference_embedding = self._encode_text(reference)

        # 计算余弦相似度
        similarity = F.cosine_similarity(
            answer_embedding, reference_embedding, dim=-1
        )

        # 转换为0-100分数
        # 余弦相似度范围是[-1, 1]，但实际使用中通常在[0, 1]
        # 我们将其映射到[0, 100]
        score = max(0, min(100, float(similarity) * 100))

        return int(round(score))

    def batch_analyze(
        self, answers: list[str], references: list[str]
    ) -> list[int]:
        """
        批量分析语义相似度

        Args:
            answers: 考生答案列表
            references: 参考答案列表

        Returns:
            相似度分数列表
        """
        if len(answers) != len(references):
            raise ValueError("答案和参考答案的数量必须相同")

        return [
            self.analyze(ans, ref) for ans, ref in zip(answers, references)
        ]
