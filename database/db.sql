-- 教师表
CREATE TABLE teacher (
    id SERIAL PRIMARY KEY,
    name VARCHAR(50) NOT NULL,
    password VARCHAR(255) NOT NULL
);

COMMENT ON COLUMN teacher.name IS '教师姓名';
COMMENT ON COLUMN teacher.password IS '登录密码（建议加密存储）';

-- 班级表
CREATE TABLE class (
    id SERIAL PRIMARY KEY,
    class_name VARCHAR(50) NOT NULL
);

COMMENT ON COLUMN class.class_name IS '班级名称';

-- 学生表
CREATE TABLE student (
    id SERIAL PRIMARY KEY,
    sid VARCHAR(20) NOT NULL UNIQUE,
    name VARCHAR(50) NOT NULL,
    class_id INT NOT NULL,
    password VARCHAR(50) NOT NULL ,
    FOREIGN KEY (class_id) REFERENCES class(id) ON DELETE CASCADE
);

COMMENT ON COLUMN student.sid IS '学号';
COMMENT ON COLUMN student.name IS '学生姓名';

-- 题库表
CREATE TABLE question_bank (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    description TEXT NOT NULL,
    author_id INT NOT NULL,
    update_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (author_id) REFERENCES teacher(id)
);

COMMENT ON COLUMN question_bank.description IS '题库描述';
COMMENT ON COLUMN question_bank.author_id IS '题库作者（教师ID）';

-- 题目表
CREATE TABLE question (
    id SERIAL PRIMARY KEY,
    pid VARCHAR(50) NOT NULL UNIQUE,
    description TEXT NOT NULL,
    answer TEXT NOT NULL,
    type VARCHAR(20) NOT NULL CHECK (type IN ('single_choice', 'multi_choice', 'short_answer', 'code')),
    options TEXT,
    analysis TEXT,
    bank_id INT NOT NULL,
    FOREIGN KEY (bank_id) REFERENCES question_bank(id) ON DELETE CASCADE
);

COMMENT ON COLUMN question.pid IS '题目编号';
COMMENT ON COLUMN question.description IS '题目描述';
COMMENT ON COLUMN question.answer IS '标准答案（可为JSON格式，支持多选/填空等）';
COMMENT ON COLUMN question.type IS '题目类型：single_choice, multi_choice, short_answer, code 等';
COMMENT ON COLUMN question.options IS '选择题选项（JSON格式），仅用于single_choice和multi_choice类型';
COMMENT ON COLUMN question.analysis IS '题目解析/AI判题反馈/教师评语';
COMMENT ON COLUMN question.bank_id IS '所属题库ID';

-- 考试表
CREATE TABLE exam (
    id SERIAL PRIMARY KEY,
    exam_id VARCHAR(50) NOT NULL UNIQUE,
    exam_name VARCHAR(100) NOT NULL,
    semester CHAR(30) NOT NULL,
    subject VARCHAR(50) NOT NULL,
    class_name VARCHAR(50) NOT NULL,
    description TEXT,
    start_time TIMESTAMP NOT NULL,
    end_time TIMESTAMP,
    limit_time INT NOT NULL,
    total_points INT DEFAULT 100,
    status TEXT NOT NULL DEFAULT 'draft' CHECK (status IN ('draft', 'published', 'ongoing', 'finished', 'archived')),
    creator_id INT NOT NULL,
    FOREIGN KEY (creator_id) REFERENCES teacher(id)
);

-- 答卷状态表
CREATE TABLE student_paper(
    id SERIAL PRIMARY KEY ,
    exam_id INT NOT NULL ,
    student_id INT NOT NULL ,
    status TEXT NOT NULL DEFAULT 'answering' CHECK ( status IN ('answering','waiting','judged','graded') ),
    question_order TEXT,
    FOREIGN KEY (exam_id) REFERENCES exam(id),
    FOREIGN KEY (student_id) REFERENCES student(id)
);

ALTER TABLE student_paper ADD COLUMN question_order TEXT;
COMMENT ON COLUMN student_paper.question_order IS '每位考生的题目乱序排列（JSON数组，存储question_id的顺序）';

COMMENT ON COLUMN exam.exam_id IS '考试编号';
COMMENT ON COLUMN exam.exam_name IS '考试名称';
COMMENT ON COLUMN exam.semester IS '学期';
COMMENT ON COLUMN exam.subject IS '考试科目';
COMMENT ON COLUMN exam.class_name IS '班级名称';
COMMENT ON COLUMN exam.description IS '考试描述';
COMMENT ON COLUMN exam.start_time IS '开始时间';
COMMENT ON COLUMN exam.end_time IS '结束时间';
COMMENT ON COLUMN exam.limit_time IS '考试时限（分钟）';
COMMENT ON COLUMN exam.total_points IS '总分';
COMMENT ON COLUMN exam.status IS '考试状态';
COMMENT ON COLUMN exam.creator_id IS '出卷人（教师ID）';

-- 考卷（考试-题目关联表）
CREATE TABLE exam_paper (
    exam_id INT NOT NULL,
    question_id INT NOT NULL,
    bank_id INT NOT NULL ,
    point INT DEFAULT 10,
    PRIMARY KEY (exam_id, bank_id,question_id),
    FOREIGN KEY (bank_id) REFERENCES question_bank(id) ON DELETE CASCADE,
    FOREIGN KEY (exam_id) REFERENCES exam(id) ON DELETE CASCADE,
    FOREIGN KEY (question_id) REFERENCES question(id) ON DELETE CASCADE
);

-- 考试记录（学生答题记录）
CREATE TABLE exam_record (
    id SERIAL PRIMARY KEY,
    exam_id VARCHAR(50) NOT NULL,
    student_id INT NOT NULL,
    question_id INT NOT NULL,
    answer TEXT,
    score NUMERIC(5,2) DEFAULT 0.00,
    submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (exam_id) REFERENCES exam(exam_id) ON DELETE CASCADE,
    FOREIGN KEY (student_id) REFERENCES student(id) ON DELETE CASCADE,
    FOREIGN KEY (question_id) REFERENCES question(id) ON DELETE CASCADE,
    UNIQUE (exam_id, student_id, question_id)
);

COMMENT ON COLUMN exam_record.answer IS '学生作答内容（可为选项、文本、代码等）';
COMMENT ON COLUMN exam_record.score IS '本题得分';
COMMENT ON COLUMN exam_record.submitted_at IS '提交时间';

-- 学生成绩总览
CREATE TABLE exam_score_summary (
    exam_id VARCHAR(50) NOT NULL,
    student_id INT NOT NULL,
    total_score NUMERIC(6,2) DEFAULT 0.00,
    rank_in_class INT,
    feedback_url VARCHAR(255),
    exam_name VARCHAR(50),
    PRIMARY KEY (exam_id, student_id),
    FOREIGN KEY (exam_id) REFERENCES exam(exam_id) ON DELETE CASCADE,
    FOREIGN KEY (student_id) REFERENCES student(id) ON DELETE CASCADE
);

COMMENT ON COLUMN exam_score_summary.feedback_url IS '反馈报告URL';

-- 作弊与处罚记录
CREATE TABLE cheating_record (
    id SERIAL PRIMARY KEY,
    exam_id VARCHAR(50) NOT NULL,
    student_id INT NOT NULL,
    capture_time TIMESTAMP NOT NULL,
    question_stem TEXT,
    description TEXT NOT NULL,
    punishment VARCHAR(100),
    report_url VARCHAR(255),
    FOREIGN KEY (exam_id) REFERENCES exam(exam_id) ON DELETE CASCADE,
    FOREIGN KEY (student_id) REFERENCES student(id) ON DELETE CASCADE
);

ALTER TABLE cheating_record ADD COLUMN question_stem TEXT;
COMMENT ON COLUMN cheating_record.capture_time IS '捕捉时间';
COMMENT ON COLUMN cheating_record.question_stem IS '涉嫌作弊的题目题干';
COMMENT ON COLUMN cheating_record.description IS '作弊描述';
COMMENT ON COLUMN cheating_record.punishment IS '处罚方式';
COMMENT ON COLUMN cheating_record.report_url IS '详细报告URL';

-- 学生申诉记录
CREATE TABLE appeal_record (
    id SERIAL PRIMARY KEY,
    exam_id VARCHAR(50) NOT NULL,
    student_id INT NOT NULL,
    appeal_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    appeal_status TEXT NOT NULL DEFAULT 'pending' CHECK (appeal_status IN ('pending', 'approved', 'rejected')),
    appeal_text TEXT NOT NULL,
    FOREIGN KEY (exam_id) REFERENCES exam(exam_id) ON DELETE CASCADE,
    FOREIGN KEY (student_id) REFERENCES student(id) ON DELETE CASCADE
);

COMMENT ON COLUMN appeal_record.appeal_time IS '申诉时间';
COMMENT ON COLUMN appeal_record.appeal_status IS '申诉状态';
COMMENT ON COLUMN appeal_record.appeal_text IS '申诉内容';
COMMENT ON COLUMN appeal_record.proof_img IS '证明图片路径（可存多个，用JSON或单独表）';

-- 个性化学习反馈表
CREATE TABLE feedback(
    id SERIAL PRIMARY KEY ,
    sid VARCHAR(20) NOT NULL,
    sname VARCHAR(50) NOT NULL,
    exam_id VARCHAR(50) NOT NULL,
    exam_name VARCHAR(100) NOT NULL,
    url VARCHAR(200) NOT NULL ,
    create_time TIMESTAMP NOT NULL ,
    FOREIGN KEY (sid) REFERENCES student(sid),
    FOREIGN KEY (exam_id) REFERENCES exam(exam_id),
    UNIQUE (sid, exam_id)
);

COMMENT ON COLUMN feedback.sid IS '某位学生的学号';
COMMENT ON COLUMN feedback.sname IS '某位学生的姓名';
COMMENT ON COLUMN feedback.exam_id IS '某位学生参加的某场考试的编号';
COMMENT ON COLUMN feedback.exam_name IS '某位学生参加的某场考试的名称';
COMMENT ON COLUMN feedback.url IS 'PDF文件存放在后端/服务端系统的何处，这是为了方便文件管理设定的链接字段';
COMMENT ON COLUMN feedback.create_time IS 'PDF文件的创建时间';

