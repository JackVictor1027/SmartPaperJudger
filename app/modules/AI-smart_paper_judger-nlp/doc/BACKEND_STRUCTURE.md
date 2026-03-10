# 五、BACKEND_STRUCTURE 后端系统设计说明

这里将说明我们的后端系统应该按照什么样的原则去设计，以及具体应该设计成什么样子。

## 5.1总览
本模块是一个纯后端处理模块，不需要数据库存储，不提供REST API接口，而是作为可导入的Python包使用。模块采用面向对象设计，使用策略模式处理不同题型，确保可扩展性。

## 5.2项目目录结构
```
smart_paper_judger_nlp/
├── __init__.py                 # 包初始化，导出主要接口
├── config/
│   ├── __init__.py
│   └── settings.py            # 配置文件（模型路径、评分权重等）
├── models/
│   ├── __init__.py
│   └── bert_base_chinese/     # BERT模型文件（自动下载）
├── core/
│   ├── __init__.py
│   ├── base.py                # 抽象基类定义
│   ├── grader.py              # 主评分器入口
│   └── schemas.py             # Pydantic数据模型
├── description/
│   ├── __init__.py
│   ├── grader.py              # 主观解答题评分器
│   ├── semantic_analyzer.py   # 语义相似度分析
│   ├── language_checker.py    # 语言表达质量检查
│   └── compliance_checker.py  # 内容合规性检查
├── programming/
│   ├── __init__.py
│   ├── grader.py              # 主观编程题评分器
│   ├── ast_analyzer.py        # AST静态分析
│   ├── code_executor.py       # 代码执行器（沙箱）
│   ├── style_checker.py       # 代码风格检查
│   └── complexity.py          # 复杂度分析
├── utils/
│   ├── __init__.py
│   ├── text_processor.py      # 文本预处理工具
│   └── test_case_generator.py # 测试用例生成器
└── tests/
    ├── __init__.py
    ├── test_description.py    # 主观解答题测试
    └── test_programming.py    # 主观编程题测试
```

## 5.3核心模块设计

### 5.3.1数据模型（core/schemas.py）
使用Pydantic定义输入输出数据模型，确保类型安全和数据验证。

```python
class GradingInput(BaseModel):
    """评分输入模型"""
    type: Literal["description", "programming"]
    question: str
    answer: str
    reference_answer: str
    scoring_points: List[str] = []
    test_cases: List[TestCase] = []

class GradingOutput(BaseModel):
    """评分输出模型"""
    success: bool
    point: int = Field(ge=0, le=100)
    review: str
    details: Optional[Dict[str, int]] = None
    error_info: Optional[ErrorInfo] = None
```

### 5.3.2抽象基类（core/base.py）
定义评分器的抽象接口，实现策略模式。

```python
class BaseGrader(ABC):
    """评分器抽象基类"""

    @abstractmethod
    def grade(self, input_data: GradingInput) -> GradingOutput:
        """执行评分，返回评分结果"""
        pass
```

### 5.3.3主评分器（core/grader.py）
作为模块入口，根据题型分发到对应的评分器。

```python
class PaperGrader:
    """主评分器，根据题型分发"""

    def __init__(self, model_path: str = None):
        self.description_grader = DescriptionGrader(model_path)
        self.programming_grader = ProgrammingGrader()

    def grade(self, input_data: GradingInput) -> GradingOutput:
        """根据题型分发到对应的评分器"""
```

## 5.4主观解答题评分流程（description/）

### 5.4.1评分器（grader.py）
```python
class DescriptionGrader(BaseGrader):
    """主观解答题评分器"""

    def grade(self, input_data) -> GradingOutput:
        # 1. 零分判定
        if self._is_zero_score(input_data):
            return self._zero_score_result()

        # 2. 各维度评分
        semantic_score = self.semantic_analyzer.analyze(...)
        content_score = self._check_completeness(...)
        language_score = self.language_checker.check(...)
        compliance_score = self.compliance_checker.check(...)

        # 3. 加权计算总分
        total_score = self._calculate_weighted_score(...)

        # 4. 生成评语
        review = self._generate_review(...)

        return GradingOutput(...)
```

### 5.4.2语义分析器（semantic_analyzer.py）
使用BERT模型计算考生答案与参考答案的语义相似度。

```python
class SemanticAnalyzer:
    """语义相似度分析器"""

    def __init__(self, model_path: str):
        from transformers import AutoTokenizer, AutoModel
        self.tokenizer = AutoTokenizer.from_pretrained(model_path)
        self.model = AutoModel.from_pretrained(model_path)

    def analyze(self, answer: str, reference: str) -> int:
        """使用BERT计算语义相似度，返回0-100分数"""
```

### 5.4.3语言检查器（language_checker.py）
检查中文语法、逻辑通顺性、连贯性。

```python
class LanguageChecker:
    """语言表达质量检查器"""

    def check(self, text: str) -> int:
        """检查语言质量，返回0-100分数"""
        # 1. 语法检查（句式结构、标点符号等）
        # 2. 逻辑连贯性检查
        # 3. 综合评分
```

### 5.4.4合规性检查器（compliance_checker.py）
检查内容是否符合法律法规和网络生态要求。

```python
class ComplianceChecker:
    """内容合规性检查器"""

    def __init__(self):
        # 可选：加载敏感词库
        self.sensitive_words = self._load_sensitive_words()

    def check(self, text: str) -> int:
        """检查内容合规性，返回0-100分数或0（不合规）"""
```

## 5.5主观编程题评分流程（programming/）

### 5.5.1评分器（grader.py）
```python
class ProgrammingGrader(BaseGrader):
    """主观编程题评分器"""

    def grade(self, input_data) -> GradingOutput:
        # 1. 代码语言检查
        if not self._is_python(input_data.answer):
            return self._not_python_result()

        # 2. 尝试执行代码
        exec_result = self.executor.execute(input_data.answer)

        # 3. 根据执行结果分支
        if exec_result.success:
            # 代码可运行，综合评分
            return self._grade_success(input_data, exec_result)
        else:
            # 代码无法运行，返回错误信息
            return self._grade_failure(exec_result)
```

### 5.5.2代码执行器（code_executor.py）
使用**子进程沙箱 + 资源限制**实现安全的代码执行。

```python
class CodeExecutor:
    """代码执行器（子进程沙箱）"""

    def __init__(self, timeout_seconds: int = 2, memory_limit_mb: int = 256):
        # 子进程执行超时时间（防止死循环）
        self.timeout_seconds = timeout_seconds
        # 仅在类 Unix 系统上生效的内存上限（子进程内部设置）
        self.memory_limit_mb = memory_limit_mb

    def execute(self, code: str, test_cases: List[TestCase]) -> ExecResult:
        """在独立子进程中执行代码并返回结果"""
        # 1. 构造一个“运行器”脚本：在子进程内部执行学生代码，查找目标函数并按 TestCase 运行
        # 2. 通过 JSON 将学生代码和测试用例注入子进程，子进程只通过 stdin/stdout 与主进程通信
        # 3. 在子进程内部（在支持的平台上）使用 resource.setrlimit 限制 CPU 时间和内存占用
        # 4. 使用 subprocess.run 设置整体超时时间；超时或异常时，将错误信息包装为 ExecResult 返回
        # 5. 正常情况下，子进程以 JSON 形式输出各测试用例的执行结果，主进程解析后返回 ExecResult
```

### 5.5.3 AST分析器（ast_analyzer.py）
静态分析代码结构、潜在问题。

```python
class ASTAnalyzer:
    """抽象语法树分析器"""

    def analyze(self, code: str) -> ASTAnalysis:
        """分析代码AST，返回结构信息"""
        import ast
        tree = ast.parse(code)
        # 分析：函数定义、类定义、导入、复杂度等
```

### 5.5.4代码风格检查器（style_checker.py）
使用pylint检查代码风格。

```python
class StyleChecker:
    """代码风格检查器"""

    def check(self, code: str) -> StyleScore:
        """检查代码风格，返回评分"""
        from pylint.lint import Run
        # 使用pylint分析代码风格
```

### 5.5.5复杂度分析器（complexity.py）
分析时间/空间复杂度。

```python
class ComplexityAnalyzer:
    """算法复杂度分析器"""

    def analyze(self, code: str, ast_result: ASTAnalysis) -> ComplexityInfo:
        """分析代码的算法复杂度"""
        # 基于AST分析循环嵌套、递归深度等
```

## 5.6配置管理（config/settings.py）

```python
class Settings:
    """全局配置"""

    # 模型配置
    MODEL_PATH: str = "models/bert_base_chinese"
    MODEL_CACHE_DIR: str = "models"

    # 评分权重配置
    DESCRIPTION_WEIGHTS = {
        "semantic_similarity": 0.5,
        "content_completeness": 0.3,
        "language_quality": 0.1,
        "compliance": 0.1
    }

    PROGRAMMING_WEIGHTS = {
        "functionality": 0.6,
        "style": 0.15,
        "structure": 0.15,
        "complexity": 0.1
    }
```

## 5.7错误处理策略

### 5.7.1错误分类
| 错误类型 | 处理方式 |
|----------|----------|
| 输入数据格式错误 | 返回success=false，具体错误信息 |
| 模型加载失败 | 返回success=false，提示检查模型路径 |
| 代码执行失败 | 返回success=true，point=0，详细错误信息 |
| 评分处理异常 | 返回success=false，异常堆栈（开发环境） |

### 5.7.2异常处理架构
```python
class GradingError(Exception):
    """评分异常基类"""
    pass

class ModelLoadError(GradingError):
    """模型加载异常"""
    pass

class CodeExecutionError(GradingError):
    """代码执行异常"""
    pass
```

## 5.8设计模式应用

| 设计模式 | 应用位置 | 目的 |
|----------|----------|------|
| 策略模式 | Grader分发 | 根据题型选择不同评分策略 |
| 工厂模式 | Grader创建 | 统一创建不同类型的Grader |
| 单例模式 | 模型加载 | 确保BERT模型只加载一次 |
| 模板方法 | BaseGrader | 定义评分流程框架，子类实现具体步骤 |
| 适配器模式 | 测试用例 | 适配不同格式的测试用例输入 |

## 5.9模块对外接口

```python
# 简单调用方式
from smart_paper_judger_nlp import PaperGrader, GradingInput

grader = PaperGrader()
result = grader.grade(GradingInput(**input_json))
print(result.json())
```

```python
# 高级调用方式（自定义配置）
from smart_paper_judger_nlp import PaperGrader
from smart_paper_judger_nlp.config import Settings

# 自定义权重
weights = Settings.DESCRIPTION_WEIGHTS.copy()
weights["semantic_similarity"] = 0.6

grader = PaperGrader(model_path="custom_model_path")
result = grader.grade(input_data)
```