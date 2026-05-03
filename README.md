# 项目结构

前端Vue 3: port - 5173
```bash
cd frontend
npm install
npm run dev
```
后端fastapi: port - 8000
```bash
uvicorn main:app --reload
```
PostgreSQL Server
运行db.sql
```bash
port: 5433
```

## 后端（Flask+PostgreSQL+NLP）
```
├── app/                          # 主应用目录
│   ├── __init__.py
│   ├── main.py                   # 应用入口（启动 Flask/FastAPI）
│   ├── config.py                 # 配置文件（数据库、密钥、路径等）
│   ├── models/                   # 数据模型（ORM 或 Pydantic）
│   │   ├── __init__.py
│   │   ├── user.py               # 用户（教师/学生）
│   │   ├── exam.py               # 考试信息
│   │   ├── question.py           # 试题（含题型、评分规则）
│   │   ├── submission.py         # 学生提交记录
│   │   └── feedback.py           # 反馈与建议记录
│   │
│   ├── routes/                   # API 路由（按功能划分）
│   │   ├── __init__.py
│   │   ├── auth.py               # 身份认证（登录、注册、MFA）
│   │   ├── teacher/              # 教师端路由
│   │   │   ├── exam_management.py
│   │   │   ├── question_bank.py
│   │   │   └── analytics.py
│   │   └── student/              # 学生端路由
│   │       ├── exam_session.py
│   │       └── submissions.py
│   │
│   ├── services/                 # 核心业务逻辑服务层
│   │   ├── __init__.py
│   │   ├── exam_service.py       # 考试组织、发布、状态管理
│   │   ├── grading_service.py    # 统一评分调度器（调用各评分模块）
│   │   ├── anti_cheat_service.py # 反作弊检测调度
│   │   └── feedback_service.py   # 个性化反馈生成
│   │
│   ├── modules/                  # 功能模块（对应项目说明中的六大模块）
│   │   ├── __init__.py
│   │   │
│   │   ├── auto_grading/         # 自动评分模块
│   │   │   ├── __init__.py
│   │   │   ├── subjective_grader/     # 主观题评分
│   │   │   │   ├── nlp_model.py       # BERT/GPT 微调模型接口
│   │   │   │   └── scorer.py          # 语义相似度/关键词/逻辑结构评分
│   │   │   └── programming_grader/    # 编程题评分
│   │   │       ├── static_analyzer.py # AST 分析、代码风格检查
│   │   │       ├── dynamic_runner.py  # 安全沙箱执行 + 测试用例验证
│   │   │       └── code_metrics.py    # 复杂度、可读性评估
│   │   │
│   │   ├── anti_cheat/           # 反作弊模块
│   │   │   ├── code_similarity.py     # CodeBERT / AST 模糊匹配
│   │   │   ├── behavior_monitor.py    # （预留）行为日志分析接口
│   │   │   └── randomizer.py          # 题目随机化（顺序/变体生成）
│   │   │
│   │   ├── data_management/      # 数据管理模块
│   │   │   ├── database.py       # DB 连接与操作封装
│   │   │   ├── backup.py         # 自动备份逻辑
│   │   │   └── privacy_compliance.py  # PIPL 合规处理（如匿名化）
│   │   │
│   │   ├── learning_feedback/    # 个性化学习反馈模块
│   │   │   ├── error_analyzer.py      # 错误模式识别
│   │   │   ├── suggestion_engine.py   # 学习路径/资源推荐
│   │   │   └── code_optimizer.py      # 代码改进建议生成
│   │   │
│   │   └── ai_tutor/             # AI 助教（可选扩展）
│   │       └── chat_interface.py      # 大模型 API 封装（如 Qwen、GPT）
│   │
│   └── utils/                    # 工具函数
│       ├── sandbox.py            # 安全代码执行环境（如 Docker/pynsbox）
│       ├── file_handler.py       # 文件上传/解析（如题库导入）
│       └── logger.py             # 统一日志记录
│
├── data/                         # 数据目录（非代码）
│   ├── datasets/                 # 训练数据（主观题标注、代码样本）
│   ├── models/                   # 训练好的 NLP 模型（.bin, .pt）
│   └── backups/                  # 数据库自动备份
│
├── tests/                        # 单元测试与集成测试
│   ├── test_grading.py
│   ├── test_anti_cheat.py
│   └── test_api.py
│
├── requirements.txt              # Python 依赖（flask/fastapi, transformers, ast, pymongo 等）
├── README.md
└── .env                          # 环境变量（SECRET_KEY, DB_URL, API_KEYS 等）
```


## 前端（Vue.js）
```
├── public/                     # 静态资源（不被 webpack 处理）
│   ├── favicon.ico
│   └── index.html
│
├── src/
│   ├── assets/                 # 静态资源（图片、样式变量等）
│   │   ├── images/
│   │   └── styles/
│   │       ├── variables.scss  # 全局 SCSS 变量
│   │       └── main.scss       # 全局样式
│   │
│   ├── components/             # 全局可复用组件
│   │   ├── ui/                 # 通用 UI 组件（按钮、卡片、表格等）
│   │   ├── layout/             # 布局组件（Header, Sidebar, Footer）
│   │   └── common/             # 业务无关但跨页面复用的组件
│   │
│   ├── composables/            # Vue 3 Composition API 逻辑复用单元
│   │   ├── useAuth.ts          # 认证状态管理
│   │   ├── useExam.ts          # 考试相关逻辑封装
│   │   └── useGrading.ts       # 判卷结果处理逻辑
│   │
│   ├── router/                 # 路由配置
│   │   └── index.ts            # 路由定义（含路由守卫）
│   │
│   ├── stores/                 # 状态管理（Pinia）
│   │   ├── authStore.ts        # 用户认证状态
│   │   ├── examStore.ts        # 当前考试/题目状态
│   │   └── feedbackStore.ts    # 反馈数据缓存
│   │
│   ├── views/                  # 页面级视图组件（按角色/功能划分）
│   │   ├── Auth/               # 认证相关页面
│   │   │   ├── LoginView.vue
│   │   │   └── RegisterView.vue
│   │   │
│   │   ├── Teacher/            # 教师端功能
│   │   │   ├── DashboardView.vue
│   │   │   ├── ExamManagementView.vue
│   │   │   ├── QuestionBankView.vue
│   │   │   ├── GradingReviewView.vue      # 查看自动评分结果，人工复核
│   │   │   └── AnalyticsView.vue          # 学生成绩/错误分析图表
│   │   │
│   │   └── Student/            # 学生端功能
│   │       ├── ExamListView.vue
│   │       ├── ExamSessionView.vue        # 在线答题界面（支持代码编辑器）
│   │       ├── SubmissionResultView.vue   # 提交后查看自动评分+反馈
│   │       └── LearningFeedbackView.vue   # 个性化学习建议详情
│   │
│   ├── services/               # API 请求封装（Axios 实例 + 接口定义）
│   │   ├── apiClient.ts        # Axios 配置（baseURL、拦截器）
│   │   ├── authApi.ts          # 认证相关 API
│   │   ├── examApi.ts          # 考试/题目 API
│   │   ├── submissionApi.ts    # 提交与评分 API
│   │   └── feedbackApi.ts      # 反馈 API
│   │
│   ├── types/                  # TypeScript 类型定义
│   │   ├── auth.d.ts
│   │   ├── exam.d.ts
│   │   ├── question.d.ts
│   │   └── submission.d.ts
│   │
│   ├── utils/                  # 工具函数
│   │   ├── codeFormatter.ts    # 代码格式化（配合 Monaco Editor）
│   │   ├── fileParser.ts       # 题库文件解析（如 CSV/JSON 导入预览）
│   │   └── helpers.ts          # 通用工具（日期格式化、深拷贝等）
│   │
│   ├── App.vue                 # 根组件
│   └── main.ts                 # 应用入口（挂载 Pinia、Router、App）
│
├── .env                        # 环境变量（VITE_API_BASE_URL 等）
├── vite.config.ts              # Vite 构建配置
├── tsconfig.json               # TypeScript 配置
├── package.json
└── README.md
```

# 前后端传输数据格式规定

学生答卷时，老师阅卷时试卷数据的格式统一为JSON，例如：
考生提交考卷(前端->后端) POST /student/exams/submit
```json
{
  "student_id": 1001,
  "exam_id": "EX20260201",
  "answers": [
    {
      "question_id": 101,
      "type": "single_choice",
      "answer": "A"
    },
    {
      "question_id": 102,
      "type": "multi_choice",
      "answer": ["B", "D"]
    },
    {
      "question_id": 103,
      "type": "short_answer",
      "answer": "自然语言处理是人工智能的重要分支。"
    },
    {
      "question_id": 104,
      "type": "code",
      "answer": "def hello():\n    print('Hello, NLP!')"
    }
  ],
  "submit_time": "2026-02-01T16:30:00Z"
}
```

老师阅卷时获取试卷(后端->前端) GET /teacher/exams/detail
```json
{
  "exam_info": {
    "exam_id": "EX20260201",
    "exam_name": "NLP基础期末考试",
    "subject": "自然语言处理"
  },
  "student_info": {
    "student_id": 1001,
    "sname": "张三",
    "class_name": "计算机2201"
  },
  "questions": [
    {
      "question_id": 101,
      "type": "single_choice",
      "description": "以下哪项不属于NLP任务？",
      "options": ["A. 机器翻译", "B. 图像识别", "C. 情感分析", "D. 文本摘要"],
      "standard_answer": "B",
      "student_answer": "A",
      "auto_score": 0,
      "manual_score": null,
      "is_auto_graded": true
    },
    {
      "question_id": 103,
      "type": "short_answer",
      "description": "简述NLP的定义。",
      "standard_answer": "自然语言处理是人工智能的重要分支。",
      "student_answer": "自然语言处理是AI的一个方向。",
      "auto_score": 0.7,
      "manual_score": null,
      "is_auto_graded": true,
      "nlp_similarity": 0.85  // 可选：显示NLP模型相似度
    }
  ],
  "total_auto_score": 0.7,
  "status": "pending_review"  // pending_review / reviewed
}
```

教师提交评分结果(前端->后端)
PUT /teacher/exams/judge
```json
{
  "student_id": 1001,
  "graded_questions": [
    {
      "question_id": 103,
      "manual_score": 0.8  // 教师修改后的分数
    }
  ],
  "reviewer_id": 201,  // 教师ID
  "review_time": "2026-02-01T17:00:00Z"
}
```


# TODO
- [x] 丰富题型支持(不只是单选题)
- [x] 考试密码设置，学生进入考试前需要输入设定的密码 
- [x] 优化试卷数据的存储和自动阅卷功能
- [ ] 实现导入考卷的功能
- [ ] 使用WebRTC，实现对考生屏幕前行为的监控，并通过机器视觉判定作弊与否