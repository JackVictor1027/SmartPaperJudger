# Smart Paper Judger NLP

一个基于NLP技术的AI自动判题和评分模块，专为中文大学教育场景设计。

## 功能特性

### 支持的题型

1. **主观解答题**（`description`）
   - 基于BERT模型的语义相似度分析
   - 中文语法和逻辑质量检查
   - 内容合规性检测
   - 多维度加权评分

2. **主观编程题**（`programming`）
   - Python代码静态分析（AST）
   - 安全的沙箱代码执行
   - 代码风格和质量检查
   - 算法复杂度分析

## 安装

### 系统要求

- Python 3.12.x
- pip 25.1.1+

### 从源码安装

```bash
# 克隆仓库
git clone https://github.com/yourusername/smart-paper-judger-nlp.git
cd smart-paper-judger-nlp

# 安装依赖
pip install -e .

# （可选）安装开发依赖
pip install -e ".[dev]"
```

### 首次运行

首次运行时，BERT模型会自动从Hugging Face下载到本地 `smart_paper_judger_nlp/models/` 目录。

## 快速开始

### 基本用法

```python
from smart_paper_judger_nlp import PaperGrader, GradingInput

# 初始化评分器
grader = PaperGrader()

# 准备输入数据
input_data = {
    "type": "description",
    "question": "为什么Python不能实现真正的多线程？",
    "answer": "因为Python有GIL全局解释器锁...",
    "reference_answer": "Python由于GIL的存在...",
    "scoring_points": ["必须提到GIL", "说明GIL作用机制"]
}

# 执行评分
result = grader.grade(GradingInput(**input_data))

# 查看结果
print(result.point)     # 85
print(result.review)    # "你的回答..."
```

### 编程题评分

```python
input_data = {
    "type": "programming",
    "question": "编写斐波那契函数",
    "answer": "def fib(n): ...",
    "reference_answer": "def fibonacci(n): ...",
    "test_cases": [
        {"input": [5], "expected": 5},
        {"input": [10], "expected": 55}
    ]
}

result = grader.grade(GradingInput(**input_data))
```

## 输入输出格式

详见 [doc/PRD.md](doc/PRD.md)。

### 输入格式

```json
{
    "type": "description|programming",
    "question": "题干内容",
    "answer": "考生答案",
    "reference_answer": "参考答案",
    "scoring_points": ["评分要点1", "评分要点2"],
    "test_cases": [{"input": [...], "expected": ...}]
}
```

### 输出格式

```json
{
    "success": true,
    "point": 85,
    "review": "评语文本",
    "details": {
        "semantic_similarity": 88,
        "content_completeness": 85,
        "language_quality": 75,
        "compliance": 100
    }
}
```

## 评分标准

### 主观解答题（总分100）

| 维度 | 权重 |
|------|------|
| 语义相似度 | 50% |
| 内容完整性 | 30% |
| 语言表达质量 | 10% |
| 合规性 | 10% |

### 主观编程题（总分100）

| 维度 | 权重 |
|------|------|
| 功能正确性 | 60% |
| 代码规范 | 15% |
| 代码结构 | 15% |
| 算法效率 | 10% |

## 开发

### 运行测试

```bash
pytest
```

### 代码格式化

```bash
black smart_paper_judger_nlp/
```

## 项目结构

```
smart_paper_judger_nlp/
├── config/          # 配置文件
├── models/          # BERT模型文件
├── core/            # 核心模块
├── description/     # 主观解答题评分
├── programming/     # 主观编程题评分
├── utils/           # 工具函数
└── tests/           # 单元测试
```

## 文档

- [产品需求文档](doc/PRD.md)
- [应用流程](doc/APP_FLOW.md)
- [技术栈](doc/TECH_STACK.md)
- [后端结构](doc/BACKEND_STRUCTURE.md)
- [实现计划](doc/IMPLEMENTATION_PLAN.md)

## 许可证

MIT License
