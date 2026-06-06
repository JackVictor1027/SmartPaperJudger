# 项目结构

## 环境配置与启动
数据库连接（必需）
```
PG_PASSWORD=your_password
```

AI助教功能（必需，用于TutorView）
```
DASHSCOPE_API_KEY=your_dashscope_key
```

PostgreSQL Server
```
1.运行db.sql
2.配置端口 port: 5433（根据自己的实际情况）
```

前端Vue 3: port - 5173
```bash
cd frontend
npm install
npm run dev
```
后端fastapi: port - 8000
```bash
pip install -r requirements.txt
python ./run_server.py
```

## 快速了解本项目

| 项目 | 信息 |
|------|------|
| 产品名称 | SmartPaperJudger 智能阅卷系统 |
| 文档版本 | v1.0.0 |
| 创建日期 | 2026-05-15 |
| 产品类型 | 在线考试与智能阅卷系统 |
| 项目类型 | 毕业设计项目 |

---

### 1. 产品概述

 1.1 产品定位

SmartPaperJudger 是一个基于人工智能技术的在线考试与智能阅卷系统，采用 B/S 架构设计，面向教育机构和学校，提供从题库管理、考试组织到智能阅卷、个性化反馈的全流程解决方案。

 1.2 核心价值

- **智能阅卷**：基于 NLP 技术实现主观题自动评分，减轻教师阅卷负担
- **作弊监测**：通过静态相似度分析和动态行为监测双重机制保障考试公平性
- **个性化反馈**：自动生成学习反馈报告，帮助学生精准提升
- **全流程管理**：覆盖考试全生命周期，提升教学管理效率

 1.3 产品愿景

打造一个技术先进、功能完善、用户体验优秀的智能教育平台，推动教育评价方式的革新，实现更加精准、个性化的教学反馈。

---

### 2. 目标用户

 2.1 主要用户群体

| 用户角色 | 用户特征 | 核心需求 |
|---------|---------|---------|
| 教师 | 需要组织考试、批改试卷、分析成绩 | 题库管理、快速阅卷、数据分析 |
| 学生 | 需要参加考试、查看成绩、获得反馈 | 便捷考试、及时反馈、成绩查询 |

 2.2 用户场景

**教师场景**：
- 创建和管理题库，添加多种题型
- 组织在线考试，设置考试参数
- 使用 AI 辅助阅卷，提高阅卷效率
- 查看成绩统计，分析教学效果
- 监控作弊行为，维护考试公平

**学生场景**：
- 浏览可用考试，参加在线考试
- 实时查看考试结果和成绩
- 获取个性化学习反馈
- 查看作弊记录，提出申诉

---

### 3. 核心功能

 3.1 功能架构图

```
SmartPaperJudger
├── 用户认证与权限管理
│   ├── 教师登录/登出
│   └── 学生登录/登出
├── 题库管理模块
│   ├── 题库 CRUD
│   ├── 题目 CRUD
│   └── 多题型支持
├── 考试管理模块
│   ├── 考试创建与配置
│   ├── 考试发布与状态管理
│   └── 考试题目组织
├── 在线考试模块
│   ├── 考试参加与答题
│   ├── 实时状态同步
│   └── 答案提交
├── AI 阅卷模块
│   ├── 客观题自动评分
│   ├── 主观题 NLP 评分
│   └── 编程题代码评分
├── 作弊监测模块
│   ├── 静态相似度检测
│   ├── 动态行为监测
│   └── 申诉处理
├── 成绩管理模块
│   ├── 成绩查询与展示
│   ├── 成绩统计分析
│   └── 数据导出
└── 个性化反馈模块
    ├── 反馈生成
    ├── PDF 报告导出
    └── 学习建议推送
```

 3.2 功能优先级

| 优先级 | 功能模块 | 说明 |
|-------|---------|------|
| P0 | 用户认证 | 系统基础功能 |
| P0 | 题库管理 | 核心功能 |
| P0 | 考试管理 | 核心功能 |
| P0 | 在线考试 | 核心功能 |
| P0 | 成绩查询 | 核心功能 |
| P1 | AI 阅卷 | 核心创新功能 |
| P1 | 作弊监测 | 核心创新功能 |
| P2 | 个性化反馈 | 增值功能 |
| P2 | 数据统计 | 增值功能 |

---

### 4. 功能详细说明

 4.1 用户认证与权限管理

4.1.1 教师认证

**功能描述**：教师通过用户名和密码登录系统，获得教师端功能访问权限。

**业务规则**：
- 用户名和密码验证
- 登录成功返回 Token（格式：`teacher_token_{teacher_id}`）
- 支持登出操作

**API 接口**：
```
POST /teacher/login
POST /teacher/logout
```

4.1.2 学生认证

**功能描述**：学生通过学号和密码登录系统，获得学生端功能访问权限。

**业务规则**：
- 学号和密码验证
- 登录成功返回 Token 和学生基本信息
- 支持登出操作

**API 接口**：
```
POST /student/login
POST /student/logout
```

---

 4.2 题库管理模块

4.2.1 题库 CRUD

**功能描述**：教师可以创建、查看、编辑和删除题库。

**数据字段**：
- `name`: 题库名称（必填）
- `description`: 题库描述（必填）
- `author_id`: 作者教师 ID（必填）
- `update_time`: 更新时间（自动）

**API 接口**：
```
GET  /teacher/question-banks/list     # 分页查询题库列表
POST /teacher/question-banks/create   # 创建题库
PUT  /teacher/question-banks/{bankId} # 更新题库
DELETE /teacher/question-banks/{bankId} # 删除题库
```

4.2.2 题目管理

**功能描述**：教师可以在题库中创建、查看、编辑和删除题目。

**支持的题型**：
- `single_choice`: 单选题
- `multi_choice`: 多选题
- `short_answer`: 简答题/解答题（主观题）
- `code`: 编程题

**数据字段**：
- `pid`: 题目编号（唯一）
- `description`: 题目描述
- `type`: 题目类型
- `options`: 选择题选项（JSON 格式）
- `answer`: 标准答案
- `analysis`: 题目解析/AI 判题反馈
- `bank_id`: 所属题库 ID

**API 接口**：
```
POST   /teacher/questions/create              # 创建题目
GET    /teacher/question-banks/{bankId}/questions # 查询题库题目
PUT    /teacher/questions/{questionId}        # 更新题目
DELETE /teacher/questions/{questionId}        # 删除题目
```

---

4.3 考试管理模块

4.3.1 考试 CRUD

**功能描述**：教师可以创建、查看、编辑和删除考试。

**数据字段**：
- `exam_id`: 考试编号（唯一）
- `exam_name`: 考试名称
- `semester`: 学期
- `subject`: 科目
- `class_name`: 班级名称
- `description`: 考试描述
- `start_time`: 开始时间
- `end_time`: 结束时间
- `limit_time`: 考试时限（分钟）
- `total_points`: 总分
- `status`: 考试状态（draft/published/ongoing/finished/archived）
- `creator_id`: 创建教师 ID

**考试状态流转**：
```
draft（草稿）→ published（已发布）→ ongoing（进行中）→ finished（已结束）→ archived（已归档）
```

**API 接口**：
```
GET    /teacher/exams                    # 分页查询考试列表
POST   /teacher/exams/create             # 创建考试
PUT    /teacher/exams/{exam_id}          # 更新考试
DELETE /teacher/exams/{exam_id}          # 删除考试
PUT    /teacher/exams/{exam_id}/publish  # 发布考试
```

4.3.2 考试题目组织

**功能描述**：教师可以添加题目到考试、设置分值、删除考试题目。

**API 接口**：
```
POST   /teacher/exams/{exam_id}/questions         # 添加题目到考试
DELETE /teacher/exams/{exam_id}/questions/{q_id}  # 删除考试题目
PUT    /teacher/exams/{exam_id}/questions/points  # 批量更新题目分值
```

---

 4.4 在线考试模块

4.4.1 考试列表

**功能描述**：学生可以查看自己班级的可用考试列表。

**业务规则**：
- 只显示已发布的考试
- 过滤已参加过的考试
- 显示考试状态和基本信息

**API 接口**：
```
GET /student/exams
```

4.4.2 参加考试

**功能描述**：学生可以开始考试、答题并提交答案。

**业务规则**：
- 验证考试时间和状态
- 验证学生权限
- 题目乱序展示（防作弊）
- 实时保存答题状态
- 超时自动提交

**API 接口**：
```
POST /student/exams/{exam_id}/start   # 开始考试
GET  /student/exams/{exam_id}         # 获取考试题目
POST /student/exams/{exam_id}/submit  # 提交答案
```

 4.4.3 考试结果查看

**功能描述**：学生可以查看已提交考试的详细结果。

**API 接口**：
```
GET /student/exams/{exam_id}/review
```

---

#### 4.5 AI 阅卷模块

 4.5.1 主观题评分

**功能描述**：使用 NLP 技术对主观题进行自动评分。

**支持的题型**：
- 解答题（`short_answer`）
- 编程题（`code`）

**评分维度**：

**解答题评分**：
- 语义相似度分析（基于 BERT）
- 内容完整性评估
- 语言表达质量检查
- 内容合规性验证

**编程题评分**：
- 代码执行测试用例
- AST 语法分析
- 代码风格检查
- 复杂度分析

**API 接口**：
```
POST /teacher/ai-grade             # 单题 AI 评分
POST /teacher/ai-grade/batch       # 批量 AI 评分
```

 4.5.2 阅卷管理

**功能描述**：教师可以查看待阅卷列表、批改学生答卷。

**阅卷状态**：
- `waiting`: 待阅卷
- `judged`: 已阅卷

**API 接口**：
```
GET  /teacher/exams/{exam_id}/grading           # 获取阅卷列表
GET  /teacher/exams/{exam_id}/grading/{s_id}    # 获取学生答卷
PUT  /teacher/exams/{exam_id}/grading           # 提交评分
```

---

#### 4.6 作弊监测模块

 4.6.1 静态检测

**功能描述**：考试结束后自动分析主观题答案相似度。

**检测方法**：
- 文本相似度分析（编辑距离、N-gram）
- 代码结构相似度（AST 标准化）
- 风险等级分类（低/中/高）

**触发时机**：考试状态从 `ongoing` 变为 `finished` 时自动执行

 4.6.2 动态检测

**功能描述**：考试进行中实时监测学生行为。

**监测行为**：
- 页面切换/标签切换
- 失去焦点
- 复制粘贴操作
- 摄像头画面变化

**API 接口**：
```
POST /student/behavior-event  # 上报行为事件
```

 4.6.3 作弊记录管理

**数据字段**：
- `exam_id`: 考试编号
- `student_id`: 学生学号
- `capture_time`: 捕捉时间
- `question_stem`: 涉嫌作弊的题目
- `description`: 作弊描述
- `punishment`: 处罚方式
- `report_url`: 详细报告 URL

**API 接口**：
```
GET    /teacher/cheating-records           # 教师查看作弊记录
DELETE /teacher/cheating-records/{id}      # 删除记录
GET    /student/cheats                     # 学生查看作弊记录
POST   /student/cheats/{id}/appeal         # 学生提交申诉
POST   /teacher/cheating-records/{id}/appeal # 教师处理申诉
```

---

#### 4.7 成绩管理模块

 4.7.1 成绩查询

**功能描述**：教师和学生可以查询考试成绩。

**教师端**：
```
GET /teacher/student-grades  # 支持按班级、考试、学期筛选和分页
```

**学生端**：
```
GET /student/records  # 查询自己的考试记录
```

 4.7.2 成绩统计

**统计指标**：
- 平均分、最高分、最低分
- 分数段分布
- 及格率
- 班级排名

**API 接口**：
```
GET /teacher/student-grades/statistics
```

---

#### 4.8 个性化反馈模块

 4.8.1 反馈生成

**功能描述**：系统自动为学生生成个性化学习反馈报告。

**报告内容**：
- 考试总体表现
- 各知识点掌握情况
- 错题分析
- 学习建议

**API 接口**：
```
POST /student/feedback/{exam_id}/generate  # 生成反馈
GET  /student/feedback/{exam_id}           # 获取反馈
```

 4.8.2 PDF 报告

**功能描述**：支持将反馈报告导出为 PDF 文件。

**API 接口**：
```
GET /student/feedback/{exam_id}/pdf  # 下载 PDF
```

---

### 5. 数据结构设计

#### 5.1 核心数据表

 5.1.1 teacher（教师表）

| 字段 | 类型 | 说明 | 约束 |
|------|------|------|------|
| id | SERIAL | 主键 | PRIMARY KEY |
| name | VARCHAR(50) | 教师姓名 | NOT NULL |
| password | VARCHAR(255) | 登录密码 | NOT NULL |

 5.1.2 class（班级表）

| 字段 | 类型 | 说明 | 约束 |
|------|------|------|------|
| id | SERIAL | 主键 | PRIMARY KEY |
| class_name | VARCHAR(50) | 班级名称 | NOT NULL |

 5.1.3 student（学生表）

| 字段 | 类型 | 说明 | 约束 |
|------|------|------|------|
| id | SERIAL | 主键 | PRIMARY KEY |
| sid | VARCHAR(20) | 学号 | UNIQUE, NOT NULL |
| name | VARCHAR(50) | 学生姓名 | NOT NULL |
| class_id | INT | 班级 ID | FOREIGN KEY |
| password | VARCHAR(50) | 登录密码 | NOT NULL |

 5.1.4 question_bank（题库表）

| 字段 | 类型 | 说明 | 约束 |
|------|------|------|------|
| id | SERIAL | 主键 | PRIMARY KEY |
| name | VARCHAR(100) | 题库名称 | NOT NULL |
| description | TEXT | 题库描述 | NOT NULL |
| author_id | INT | 作者 ID | FOREIGN KEY |
| update_time | TIMESTAMP | 更新时间 | DEFAULT NOW() |

 5.1.5 question（题目表）

| 字段 | 类型 | 说明 | 约束 |
|------|------|------|------|
| id | SERIAL | 主键 | PRIMARY KEY |
| pid | VARCHAR(50) | 题目编号 | UNIQUE, NOT NULL |
| description | TEXT | 题目描述 | NOT NULL |
| answer | TEXT | 标准答案 | NOT NULL |
| type | VARCHAR(20) | 题目类型 | CHECK |
| options | TEXT | 选择题选项 | - |
| analysis | TEXT | 题目解析 | - |
| bank_id | INT | 题库 ID | FOREIGN KEY |

**题型枚举值**：`single_choice`, `multi_choice`, `short_answer`, `code`

 5.1.6 exam（考试表）

| 字段 | 类型 | 说明 | 约束 |
|------|------|------|------|
| id | SERIAL | 主键 | PRIMARY KEY |
| exam_id | VARCHAR(50) | 考试编号 | UNIQUE, NOT NULL |
| exam_name | VARCHAR(100) | 考试名称 | NOT NULL |
| semester | CHAR(30) | 学期 | NOT NULL |
| subject | VARCHAR(50) | 科目 | NOT NULL |
| class_name | VARCHAR(50) | 班级名称 | NOT NULL |
| description | TEXT | 考试描述 | - |
| start_time | TIMESTAMP | 开始时间 | NOT NULL |
| end_time | TIMESTAMP | 结束时间 | - |
| limit_time | INT | 考试时限（分钟） | NOT NULL |
| total_points | INT | 总分 | DEFAULT 100 |
| status | TEXT | 考试状态 | CHECK |
| creator_id | INT | 创建教师 ID | FOREIGN KEY |

**状态枚举值**：`draft`, `published`, `ongoing`, `finished`, `archived`

 5.1.7 exam_paper（考试-题目关联表）

| 字段 | 类型 | 说明 | 约束 |
|------|------|------|------|
| exam_id | INT | 考试 ID | PRIMARY KEY |
| question_id | INT | 题目 ID | PRIMARY KEY |
| bank_id | INT | 题库 ID | PRIMARY KEY |
| point | INT | 分值 | DEFAULT 10 |

 5.1.8 student_paper（答卷状态表）

| 字段 | 类型 | 说明 | 约束 |
|------|------|------|------|
| id | SERIAL | 主键 | PRIMARY KEY |
| exam_id | INT | 考试 ID | FOREIGN KEY |
| student_id | INT | 学生 ID | FOREIGN KEY |
| status | TEXT | 答卷状态 | CHECK |
| question_order | TEXT | 题目排序（JSON） | - |

**状态枚举值**：`answering`, `waiting`, `judged`, `graded`

 5.1.9 exam_record（答题记录表）

| 字段 | 类型 | 说明 | 约束 |
|------|------|------|------|
| id | SERIAL | 主键 | PRIMARY KEY |
| exam_id | VARCHAR(50) | 考试编号 | FOREIGN KEY |
| student_id | INT | 学生 ID | FOREIGN KEY |
| question_id | INT | 题目 ID | FOREIGN KEY |
| answer | TEXT | 学生答案 | - |
| score | NUMERIC(5,2) | 得分 | DEFAULT 0 |
| submitted_at | TIMESTAMP | 提交时间 | DEFAULT NOW() |

 5.1.10 cheating_record（作弊记录表）

| 字段 | 类型 | 说明 | 约束 |
|------|------|------|------|
| id | SERIAL | 主键 | PRIMARY KEY |
| exam_id | VARCHAR(50) | 考试编号 | FOREIGN KEY |
| student_id | INT | 学生 ID | FOREIGN KEY |
| capture_time | TIMESTAMP | 捕捉时间 | NOT NULL |
| question_stem | TEXT | 涉疑题目 | - |
| description | TEXT | 作弊描述 | NOT NULL |
| punishment | VARCHAR(100) | 处罚方式 | - |
| report_url | VARCHAR(255) | 报告 URL | - |

 5.1.11 appeal_record（申诉记录表）

| 字段 | 类型 | 说明 | 约束 |
|------|------|------|------|
| id | SERIAL | 主键 | PRIMARY KEY |
| exam_id | VARCHAR(50) | 考试编号 | FOREIGN KEY |
| student_id | INT | 学生 ID | FOREIGN KEY |
| appeal_time | TIMESTAMP | 申诉时间 | DEFAULT NOW() |
| appeal_status | TEXT | 申诉状态 | CHECK |
| appeal_text | TEXT | 申诉内容 | NOT NULL |

**状态枚举值**：`pending`, `approved`, `rejected`

 5.1.12 feedback（反馈表）

| 字段 | 类型 | 说明 | 约束 |
|------|------|------|------|
| id | SERIAL | 主键 | PRIMARY KEY |
| sid | VARCHAR(20) | 学生学号 | FOREIGN KEY |
| sname | VARCHAR(50) | 学生姓名 | NOT NULL |
| exam_id | VARCHAR(50) | 考试编号 | FOREIGN KEY |
| exam_name | VARCHAR(100) | 考试名称 | NOT NULL |
| url | VARCHAR(200) | PDF 文件路径 | NOT NULL |
| create_time | TIMESTAMP | 创建时间 | NOT NULL |

---

#### 5.2 数据库 ER 关系

```
teacher (1) ───< (N) question_bank (1) ───< (N) question
       │                                           │
       │                                           │
       └──────────────< (N) exam ─────────────────┘
                             │
                             │ (1)
                             │
                    exam_paper (M:N)
                             │
                    exam ──> (N) question
                             │
                             │ (1)
                             │
                  student_paper ──────────┐
                             │             │
                             │ (N)         │ (1)
                             │             │
                          student          │
                             │             │
                             │ (N)         │
                             │             │
                    exam_record <──────────┘
                             │
                             │ (N)
                             │
                    cheating_record
                             │
                             │ (1)
                             │
                    appeal_record
```

---

### 6. API 接口设计

#### 6.1 认证相关

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | /teacher/login | 教师登录 |
| POST | /teacher/logout | 教师登出 |
| POST | /student/login | 学生登录 |
| POST | /student/logout | 学生登出 |

#### 6.2 题库相关

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /teacher/question-banks/list | 获取题库列表 |
| POST | /teacher/question-banks/create | 创建题库 |
| PUT | /teacher/question-banks/{bankId} | 更新题库 |
| DELETE | /teacher/question-banks/{bankId} | 删除题库 |
| GET | /teacher/question-banks/{bankId}/questions | 获取题库题目 |
| POST | /teacher/questions/create | 创建题目 |
| PUT | /teacher/questions/{questionId} | 更新题目 |
| DELETE | /teacher/questions/{questionId} | 删除题目 |

#### 6.3 考试相关

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /teacher/exams | 获取考试列表 |
| POST | /teacher/exams/create | 创建考试 |
| PUT | /teacher/exams/{exam_id} | 更新考试 |
| DELETE | /teacher/exams/{exam_id} | 删除考试 |
| PUT | /teacher/exams/{exam_id}/publish | 发布考试 |
| GET | /teacher/exams/detail/{exam_id} | 获取考试详情 |
| POST | /teacher/exams/{exam_id}/questions | 添加题目到考试 |
| DELETE | /teacher/exams/{exam_id}/questions/{q_id} | 删除考试题目 |
| PUT | /teacher/exams/{exam_id}/questions/points | 更新题目分值 |

#### 6.4 学生考试相关

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /student/exams | 获取可用考试列表 |
| GET | /student/exams/{exam_id} | 获取考试详情 |
| POST | /student/exams/{exam_id}/start | 开始考试 |
| POST | /student/exams/{exam_id}/submit | 提交答案 |
| GET | /student/exams/{exam_id}/review | 获取考试结果 |
| GET | /student/records | 获取考试记录列表 |

#### 6.5 阅卷相关

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /teacher/exams/{exam_id}/grading | 获取阅卷列表 |
| GET | /teacher/exams/{exam_id}/grading/{s_id} | 获取学生答卷 |
| PUT | /teacher/exams/{exam_id}/grading | 提交评分 |
| POST | /teacher/ai-grade | AI 单题评分 |
| POST | /teacher/ai-grade/batch | AI 批量评分 |

#### 6.6 成绩相关

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /teacher/student-grades | 获取学生成绩列表 |
| GET | /teacher/student-grades/statistics | 获取成绩统计 |
| GET | /teacher/student-grades/class-exams | 获取班级考试列表 |

#### 6.7 作弊监测相关

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /teacher/cheating-records | 获取作弊记录（教师） |
| DELETE | /teacher/cheating-records/{id} | 删除作弊记录 |
| POST | /teacher/cheating-records/{id}/appeal | 处理申诉 |
| GET | /student/cheats | 获取作弊记录（学生） |
| POST | /student/cheats/{id}/appeal | 提交申诉 |
| POST | /student/behavior-event | 上报行为事件 |

#### 6.8 反馈相关

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /student/feedback/{exam_id} | 获取反馈 |
| POST | /student/feedback/{exam_id}/generate | 生成反馈 |
| GET | /student/feedback/{exam_id}/pdf | 下载反馈 PDF |
| GET | /student/feedback/records | 获取反馈记录列表 |

---

### 7. 非功能性需求

#### 7.1 性能要求

| 指标 | 要求 |
|------|------|
| 响应时间 | API 响应时间 < 500ms（P95） |
| 并发用户 | 支持 100+ 学生同时参加考试 |
| 数据库 | 支持万级题目、千级考试记录 |

#### 7.2 安全要求

- 密码加密存储
- JWT Token 认证
- SQL 注入防护
- XSS 防护
- CORS 配置

#### 7.3 可用性要求

| 指标 | 要求 |
|------|------|
| 系统可用性 | > 99% |
| 数据备份 | 每日自动备份 |
| 错误处理 | 优雅降级 |

#### 7.4 兼容性要求

| 类型 | 支持 |
|------|------|
| 浏览器 | Chrome 90+, Edge 90+, Firefox 88+, Safari 14+ |
| 屏幕分辨率 | 1366x768 及以上 |

---

### 8. 技术架构

#### 8.1 技术栈

 后端

| 技术 | 版本 | 用途 |
|------|------|------|
| Python | 3.10+ | 开发语言 |
| FastAPI | 0.104+ | Web 框架 |
| SQLAlchemy | 2.0+ | ORM |
| Pydantic | 2.0+ | 数据验证 |
| PostgreSQL | 14+ | 数据库 |
| PyTorch | 2.0+ | 深度学习 |
| Transformers | 4.30+ | NLP 模型 |
| fpdf | 1.7+ | PDF 生成 |
| uvicorn | - | ASGI 服务器 |

 前端

| 技术 | 版本 | 用途 |
|------|------|------|
| Vue.js | 3.4+ | 前端框架 |
| TypeScript | 5.4+ | 类型系统 |
| Vite | 5.1+ | 构建工具 |
| Element Plus | 2.6+ | UI 组件库 |
| Pinia | 2.1+ | 状态管理 |
| Vue Router | 4.3+ | 路由管理 |
| Axios | 1.6+ | HTTP 客户端 |
| face-api.js | 0.22+ | 人脸识别 |

#### 8.2 系统架构

```
┌─────────────────────────────────────────────────────────────┐
│                         用户层                               │
│  ┌──────────────┐              ┌──────────────┐             │
│  │   教师端     │              │   学生端     │             │
│  │  (Vue 3 SPA) │              │  (Vue 3 SPA) │             │
│  └──────────────┘              └──────────────┘             │
└─────────────────────────────────────────────────────────────┘
                            ↓ HTTP/REST
┌─────────────────────────────────────────────────────────────┐
│                      API 网关层                             │
│                   FastAPI (Uvicorn)                         │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│                      业务逻辑层                             │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐   │
│  │ 认证服务 │  │ 考试服务 │  │ 阅卷服务 │  │ 监测服务 │   │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘   │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│                      AI 模块层                              │
│  ┌────────────────────┐      ┌────────────────────┐        │
│  │  AI 阅卷引擎       │      │  作弊检测引擎      │        │
│  │  - BERT 语义分析  │      │  - 相似度分析      │        │
│  │  - 代码执行       │      │  - 行为监测        │        │
│  └────────────────────┘      └────────────────────┘        │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│                      数据访问层                             │
│                    SQLAlchemy 2.0 (异步)                    │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│                      数据存储层                             │
│                   PostgreSQL 数据库                         │
└─────────────────────────────────────────────────────────────┘
```

#### 8.3 部署架构

```
┌─────────────────────────────────────────────────────────┐
│                      用户终端                            │
│              浏览器访问 http://server:5173              │
└─────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────┐
│              应用服务器 (单机部署)                       │
│  ┌─────────────────────────────────────────────┐       │
│  │  前端静态资源 (Vite build output)            │       │
│  └─────────────────────────────────────────────┘       │
│  ┌─────────────────────────────────────────────┐       │
│  │  后端服务 (Uvicorn + FastAPI) :8000         │       │
│  └─────────────────────────────────────────────┘       │
│  ┌─────────────────────────────────────────────┐       │
│  │  PostgreSQL 数据库 :5433                     │       │
│  └─────────────────────────────────────────────┘       │
└─────────────────────────────────────────────────────────┘
```

---

### 9. 用户流程

#### 9.1 教师端核心流程

 9.1.1 创建考试流程

```
1. 教师登录系统
2. 创建/选择题库
3. 添加题目到题库
4. 创建新考试
5. 从题库添加题目到考试
6. 设置题目分值
7. 设置考试时间、班级等参数
8. 发布考试
```

 9.1.2 阅卷流程

```
1. 查看待阅卷列表
2. 选择学生答卷
3. 查看学生答案
4. 客观题自动评分
5. 主观题使用 AI 辅助评分
6. 教师确认或调整分数
7. 提交评分
8. 生成学习反馈报告
```

 9.1.3 作弊处理流程

```
1. 考试结束自动触发静态检测
2. 查看作弊记录列表
3. 查看详细作弊报告
4. 学生提交申诉（可选）
5. 教师审核申诉
6. 批准/驳回申诉
```

#### 9.2 学生端核心流程

 9.2.1 参加考试流程

```
1. 学生登录系统
2. 查看可用考试列表
3. 选择考试
4. 点击开始考试
5. 系统验证权限
6. 展示题目（乱序）
7. 学生答题
8. 提交答案
9. 查看即时成绩（客观题）
10. 等待主观题阅卷
11. 查看最终成绩
```

 9.2.2 查看反馈流程

```
1. 进入反馈页面
2. 选择考试
3. 查看学习反馈报告
4. 下载 PDF 报告
```

---

### 10. 开发与测试

#### 10.1 开发环境

**后端**：
```bash
# 安装依赖
pip install -r requirements.txt

# 配置数据库
psql -U postgres -p 5433
\i database/db.sql

# 启动服务
uvicorn main:app --reload
```

**前端**：
```bash
cd frontend
npm install
npm run dev
```

#### 10.2 测试策略

| 测试类型 | 覆盖范围 |
|---------|---------|
| 单元测试 | NLP 模块、评分器、检测器 |
| 集成测试 | API 接口测试 |
| 端到端测试 | 核心用户流程 |
| 性能测试 | 并发考试、批量阅卷 |

---

### 11. 版本规划

#### 11.1 已完成功能 (v1.0.0)

- ✅ 用户认证与权限管理
- ✅ 题库与题目管理
- ✅ 考试创建与管理
- ✅ 在线考试功能
- ✅ 客观题自动评分
- ✅ 主观题 AI 阅卷（解答题、编程题）
- ✅ 静态作弊检测
- ✅ 动态作弊监测（WebRTC）
- ✅ 成绩查询与统计
- ✅ 个性化学习反馈
- ✅ 申诉功能

#### 11.2 未来规划

| 优先级 | 功能 | 说明 |
|-------|------|------|
| P1 | 移动端适配 | 响应式设计优化 |
| P1 | 实时通知 | 考试状态变更通知 |
| P2 | 数据导入导出 | Excel 批量导入题目/学生 |
| P2 | 更丰富的统计图表 | 成绩趋势分析 |
| P3 | 在线监考视频 | 摄像头画面录制 |
| P3 | 协作阅卷 | 多教师同时阅卷 |

---

### 12. 附录

#### 12.1 术语表

| 术语 | 说明 |
|------|------|
| AI 阅卷 | 基于人工智能技术的自动评分 |
| NLP | 自然语言处理 |
| BERT | 基于Transformer的预训练语言模型 |
| AST | 抽象语法树 |
| 静态检测 | 考试后对答案的相似度分析 |
| 动态检测 | 考试中的实时行为监测 |

#### 12.2 参考文档

- 数据库表结构文档: `数据库表结构文档.md`
- 系统功能测试用例: `系统主要功能测试用例.md`
- 毕业设计报告: `毕业设计报告.md`

---

**文档更新记录**

| 版本 | 日期 | 更新内容 | 更新人 |
|------|------|---------|--------|
| 1.0.0 | 2026-05-15 | 初始版本，完整 PRD 文档 | Claude |

---

*本文档为 SmartPaperJudger 项目的官方产品需求文档，所有功能需求以本文档为准。*

# TODO
- [x] 丰富题型支持(不只是单选题)
- [x] 考试密码设置，学生进入考试前需要输入设定的密码 
- [x] 优化试卷数据的存储和自动阅卷功能
- [ ] 实现导入考卷的功能
- [x] 使用WebRTC，实现对考生屏幕前行为的监控，并通过机器视觉判定作弊与否