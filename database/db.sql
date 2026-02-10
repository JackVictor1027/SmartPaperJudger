-- 教师表
CREATE TABLE teacher (
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(50) NOT NULL COMMENT '教师姓名',
    password VARCHAR(255) NOT NULL COMMENT '登录密码（建议加密存储）'
);

-- 班级表
CREATE TABLE class (
    id INT PRIMARY KEY AUTO_INCREMENT,
    class_name VARCHAR(50) NOT NULL COMMENT '班级名称'
);

-- 学生表
CREATE TABLE student (
    id INT PRIMARY KEY AUTO_INCREMENT,
    sid VARCHAR(20) UNIQUE NOT NULL COMMENT '学号',
    name VARCHAR(50) NOT NULL COMMENT '学生姓名',
    class_id INT NOT NULL,
    FOREIGN KEY (class_id) REFERENCES class(id) ON DELETE CASCADE
);

-- 题库表
CREATE TABLE question_bank (
    id INT PRIMARY KEY AUTO_INCREMENT,
    description TEXT COMMENT '题库描述',
    author_id INT NOT NULL COMMENT '题库作者（教师ID）',
    update_time DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (author_id) REFERENCES teacher(id)
);

-- 题目表
CREATE TABLE question (
    id INT PRIMARY KEY AUTO_INCREMENT,
    pid VARCHAR(50) UNIQUE NOT NULL COMMENT '题目编号',
    description TEXT NOT NULL COMMENT '题目描述',
    answer TEXT NOT NULL COMMENT '标准答案（可为JSON格式，支持多选/填空等）',
    type VARCHAR(20) NOT NULL COMMENT '题目类型：single_choice, multi_choice, short_answer, code 等',
    point INT NOT NULL DEFAULT 1 COMMENT '分值',
    bank_id INT NOT NULL COMMENT '所属题库ID',
    FOREIGN KEY (bank_id) REFERENCES question_bank(id) ON DELETE CASCADE
);

-- 考试表
CREATE TABLE exam (
    id INT PRIMARY KEY AUTO_INCREMENT,
    exam_id VARCHAR(50) UNIQUE NOT NULL COMMENT '考试编号',
    exam_name VARCHAR(100) NOT NULL COMMENT '考试名称',
    subject VARCHAR(50) NOT NULL COMMENT '考试科目',
    start_time DATETIME NOT NULL COMMENT '开始时间',
    limit_time INT NOT NULL COMMENT '考试时限（分钟）',
    status ENUM('draft', 'published', 'ongoing', 'finished', 'archived') DEFAULT 'draft' COMMENT '考试状态',
    creator_id INT NOT NULL COMMENT '出卷人（教师ID）',
    FOREIGN KEY (creator_id) REFERENCES teacher(id)
);

-- 考卷（考试-题目关联表）—— 一份考卷由多个题目组成
CREATE TABLE exam_paper (
    exam_id VARCHAR(50) NOT NULL,
    question_id INT NOT NULL,
    PRIMARY KEY (exam_id, question_id),
    FOREIGN KEY (exam_id) REFERENCES exam(exam_id) ON DELETE CASCADE,
    FOREIGN KEY (question_id) REFERENCES question(id) ON DELETE CASCADE
);

-- 考试记录（学生答题记录）
CREATE TABLE exam_record (
    id INT PRIMARY KEY AUTO_INCREMENT,
    exam_id VARCHAR(50) NOT NULL,
    student_id INT NOT NULL,
    question_id INT NOT NULL,
    answer TEXT COMMENT '学生作答内容（可为选项、文本、代码等）',
    score DECIMAL(5,2) DEFAULT 0.00 COMMENT '本题得分',
    submitted_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (exam_id) REFERENCES exam(exam_id) ON DELETE CASCADE,
    FOREIGN KEY (student_id) REFERENCES student(id) ON DELETE CASCADE,
    FOREIGN KEY (question_id) REFERENCES question(id) ON DELETE CASCADE,
    UNIQUE KEY unique_answer (exam_id, student_id, question_id)
);

-- 学生成绩总览（可选：用于快速查询总分和排名）
CREATE TABLE exam_score_summary (
    exam_id VARCHAR(50) NOT NULL,
    student_id INT NOT NULL,
    total_score DECIMAL(6,2) DEFAULT 0.00,
    rank_in_class INT,
    feedback_url VARCHAR(255) COMMENT '反馈报告URL',
    PRIMARY KEY (exam_id, student_id),
    FOREIGN KEY (exam_id) REFERENCES exam(exam_id) ON DELETE CASCADE,
    FOREIGN KEY (student_id) REFERENCES student(id) ON DELETE CASCADE
);

-- 作弊与处罚记录
CREATE TABLE cheating_record (
    id INT PRIMARY KEY AUTO_INCREMENT,
    exam_id VARCHAR(50) NOT NULL,
    student_id INT NOT NULL,
    capture_time DATETIME NOT NULL COMMENT '捕捉时间',
    description TEXT NOT NULL COMMENT '作弊描述',
    punishment VARCHAR(100) COMMENT '处罚方式',
    report_url VARCHAR(255) COMMENT '详细报告URL',
    FOREIGN KEY (exam_id) REFERENCES exam(exam_id) ON DELETE CASCADE,
    FOREIGN KEY (student_id) REFERENCES student(id) ON DELETE CASCADE
);

-- 学生申诉记录
CREATE TABLE appeal_record (
    id INT PRIMARY KEY AUTO_INCREMENT,
    exam_id VARCHAR(50) NOT NULL,
    student_id INT NOT NULL,
    appeal_time DATETIME DEFAULT CURRENT_TIMESTAMP,
    appeal_status ENUM('pending', 'approved', 'rejected') DEFAULT 'pending',
    appeal_text TEXT NOT NULL COMMENT '申诉内容',
    proof_img VARCHAR(255) COMMENT '证明图片路径（可存多个，用JSON或单独表）',
    FOREIGN KEY (exam_id) REFERENCES exam(exam_id) ON DELETE CASCADE,
    FOREIGN KEY (student_id) REFERENCES student(id) ON DELETE CASCADE
);