from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Literal, Optional, List, Dict
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text, func
from contextlib import asynccontextmanager
import logging

from database import init_db, close_db, get_session
from database.queries import TeacherQuery, StudentQuery
from database.queries.teacher import TeacherCreate
from services import start_status_processor, stop_status_processor

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    init_db(echo=False)

    # 启动考试状态管理后台进程
    start_status_processor(check_interval=30)
    logger.info("Application started")

    yield

    # 停止考试状态管理后台进程
    await stop_status_processor()
    await close_db()
    logger.info("Application shutdown")


app = FastAPI(title="SmartPaperJudger API", lifespan=lifespan)

# CORS 中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# 请求体模型
class LoginRequest(BaseModel):
    username: str
    password: str
    role: Literal["teacher", "student"]

class QuestionBank(BaseModel):
    author_id: int
    name: str
    description: str

class QuestionCreate(BaseModel):
    bank_id: int
    type: str
    content: str
    options: list[str]
    correct_answer: str
    analysis: Optional[str] = None

class QuestionUpdate(BaseModel):
    description: str
    bank_id: int
    type: str
    answer: dict


@app.post("/teacher/login")
async def teacher_login(
    request: LoginRequest,
    session: AsyncSession = Depends(get_session)
):
    """教师登录"""
    teacher_query = TeacherQuery(session)
    teacher = await teacher_query.find_by_name(request.username)

    if teacher and await teacher_query.verify_password(teacher["id"], request.password):
        return {
            "access_token": f"teacher_token_{teacher['id']}",
            "token_type": "bearer",
            "user": {
                "id": teacher["id"],
                "username": teacher["name"],
                "name": teacher["name"],
                "role": "teacher"
            }
        }
    raise HTTPException(status_code=401, detail="用户名或密码错误")

@app.get("/teacher/question-banks/list")
async def get_question_banks(
    page: Optional[int] = 1,
    page_size: Optional[int] = 10,
    session: AsyncSession = Depends(get_session)
):
    """获取题库列表"""
    # 计算 offset 和 limit
    offset = (page - 1) * page_size

    # 查询题库列表（带教师姓名和题目数量）
    list_sql = """
        SELECT qb.id, qb.name, qb.description, qb.author_id,
               t.name as author, qb.update_time as updated_at,
               (SELECT COUNT(*) FROM question q WHERE q.bank_id = qb.id) as question_count
        FROM question_bank qb
        LEFT JOIN teacher t ON qb.author_id = t.id
        ORDER BY qb.update_time DESC
        LIMIT :limit OFFSET :offset
    """

    # 查询总数
    count_sql = "SELECT COUNT(*) as total FROM question_bank"

    # 执行查询
    result = await session.execute(text(list_sql), {"limit": page_size, "offset": offset})
    items = [dict(row._mapping) for row in result.fetchall()]

    count_result = await session.execute(text(count_sql))
    total = count_result.scalar() or 0

    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size
    }

@app.post("/teacher/question-banks/create")
async def create_question_bank(
        request: QuestionBank,
        session: AsyncSession = Depends(get_session)
):
    """教师 创建题库"""
    from sqlalchemy import text

    # 检查是否已存在同名题库
    check_sql = "SELECT id FROM question_bank WHERE name = :name AND author_id = :author_id"
    result = await session.execute(text(check_sql), {"name": request.name, "author_id": request.author_id})
    existing = result.fetchone()

    if existing is not None:
        raise HTTPException(status_code=400, detail="题库名称已存在")

    teacher_create = TeacherCreate(session)
    q_bank = await teacher_create.create_question_bank(request)

    if q_bank:
        return q_bank
    raise HTTPException(status_code=500, detail="创建题库失败")

# 删除题库
@app.delete("/teacher/question-banks/{bankId}")
async def delete_question_bank(
    bankId:int,
    session: AsyncSession = Depends(get_session)
):
    teacher_delete = TeacherCreate(session)
    q_bank = await teacher_delete.delete_question_bank(bankId)

    if q_bank:
        return q_bank
    raise HTTPException(status_code=500,detail="删除题库失败")

@app.put("/teacher/question-banks/{bankId}")
async def update_question_bank(
        bankId: int,
        request: QuestionBank,
        session: AsyncSession = Depends(get_session)
):
    """教师 更新题库"""
    teacher_update = TeacherCreate(session)
    q_bank = await teacher_update.update_question_bank(bankId, request)
    if q_bank:
        return q_bank
    raise HTTPException(status_code=500, detail="更新题库失败")

@app.post("/teacher/questions/create")
async def create_question(
        request: QuestionCreate,
        session: AsyncSession = Depends(get_session)
):
    """教师创建题目"""
    import json
    import uuid
    from sqlalchemy import text

    # 生成唯一的题目编号
    pid = f"Q_{uuid.uuid4().hex[:12].upper()}"

    # 将选项和答案序列化为JSON
    answer_data = {
        "options": request.options,
        "correct_answer": request.correct_answer,
        "analysis": request.analysis
    }
    answer_json = json.dumps(answer_data, ensure_ascii=False)

    # 插入题目
    insert_sql = """
        INSERT INTO question (pid, description, answer, type, bank_id)
        VALUES (:pid, :description, :answer, :type, :bank_id)
        RETURNING id, pid, description, answer, type, bank_id
    """

    result = await session.execute(
        text(insert_sql),
        {
            "pid": pid,
            "description": request.content,
            "answer": answer_json,
            "type": request.type,
            "bank_id": request.bank_id
        }
    )
    await session.commit()
    created_question = result.fetchone()

    return {
        "id": created_question.id,
        "bank_id": created_question.bank_id,
        "type": created_question.type,
        "content": created_question.description,
        "options": request.options,
        "correct_answer": request.correct_answer,
        "analysis": request.analysis
    }

@app.get("/teacher/question-banks/{bankId}/questions")
async def list_questions(
        bankId: int,
        session: AsyncSession = Depends(get_session)
):
    import json

    query_sql = """
        SELECT id, pid, description, answer, type, bank_id
        FROM question
        WHERE bank_id = :bank_id
        ORDER BY id ASC
    """
    result = await session.execute(text(query_sql), {"bank_id": bankId})
    rows = result.fetchall()

    questions = []
    for row in rows:
        # 解析 answer JSON 字段
        answer_data = json.loads(row.answer) if row.answer else {}

        questions.append({
            "id": row.id,
            "bank_id": row.bank_id,
            "type": row.type,
            "content": row.description,
            "options": answer_data.get("options", []),
            "correct_answer": answer_data.get("correct_answer", ""),
            "analysis": answer_data.get("analysis", "")
        })

    return questions

@app.put("/teacher/questions/{questionId}")
async def update_question(
        questionId: int,
        request: QuestionCreate,
        session: AsyncSession = Depends(get_session)
    ):
    """更新题目信息"""
    import json

    # 将选项和答案序列化为JSON
    answer_data = {
        "options": request.options,
        "correct_answer": request.correct_answer,
        "analysis": request.analysis
    }
    answer_json = json.dumps(answer_data, ensure_ascii=False)

    # 更新题目
    update_sql = """
        UPDATE question
        SET description = :description, answer = :answer, type = :type, bank_id = :bank_id
        WHERE id = :question_id
        RETURNING id, pid, description, answer, type, bank_id
    """

    result = await session.execute(
        text(update_sql),
        {
            "question_id": questionId,
            "description": request.content,
            "answer": answer_json,
            "type": request.type,
            "bank_id": request.bank_id
        }
    )
    await session.commit()
    updated_question = result.fetchone()

    if not updated_question:
        raise HTTPException(status_code=404, detail="题目不存在")

    return {
        "id": updated_question.id,
        "bank_id": updated_question.bank_id,
        "type": updated_question.type,
        "content": updated_question.description,
        "options": request.options,
        "correct_answer": request.correct_answer,
        "analysis": request.analysis
    }

@app.delete("/teacher/questions/{questionId}")
async def delete_question(
        questionId: int,
        session: AsyncSession = Depends(get_session)
    ):
    """删除题目"""
    teacher_query = TeacherCreate(session)
    result = await teacher_query.delete_question(questionId)

    if not result:
        raise HTTPException(status_code=404, detail="题目不存在")

    return {"message": "删除成功"}


@app.get("/teacher/student-grades")
async def get_student_grades(
    class_name: Optional[str] = None,
    exam_name: Optional[str] = None,
    semester: Optional[str] = None,
    sort_by: Optional[str] = "score_desc",
    page: Optional[int] = 1,
    page_size: Optional[int] = 10,
    session: AsyncSession = Depends(get_session)
):
    """
    获取学生成绩列表（教师端）

    支持的筛选条件：
    - class_name: 按班级名称筛选
    - exam_name: 按考试名称筛选
    - semester: 按学期筛选
    - sort_by: 排序方式 (score_desc: 成绩降序, score_asc: 成绩升序, student_id: 学号)

    支持分页查询
    """
    # 计算 offset
    offset = (page - 1) * page_size

    # 构建查询条件和参数
    where_conditions = []
    params = {"limit": page_size, "offset": offset}

    if class_name:
        where_conditions.append("AND c.class_name = :class_name")
        params["class_name"] = class_name

    if exam_name:
        where_conditions.append("AND e.exam_name = :exam_name")
        params["exam_name"] = exam_name

    if semester:
        where_conditions.append("AND e.semester = :semester")
        params["semester"] = semester

    # 构建排序
    order_by = "ORDER BY "
    if sort_by == "score_desc":
        order_by += "CAST(ess.total_score AS DECIMAL) DESC"
    elif sort_by == "score_asc":
        order_by += "CAST(ess.total_score AS DECIMAL) ASC"
    elif sort_by == "student_id":
        order_by += "s.sid ASC"
    else:
        order_by += "e.start_time DESC, CAST(ess.total_score AS DECIMAL) DESC"

    where_clause = " ".join(where_conditions) if where_conditions else ""

    # 查询学生成绩列表（多表联接）
    list_sql = f"""
        SELECT
            ess.exam_id,
            ess.student_id,
            ess.total_score,
            ess.rank_in_class,
            s.sid,
            s.name,
            c.class_name,
            e.exam_name,
            e.subject,
            e.semester,
            e.start_time
        FROM exam_score_summary ess
        JOIN student s ON ess.student_id = s.id
        JOIN class c ON s.class_id = c.id
        JOIN exam e ON ess.exam_id = e.exam_id
        WHERE 1=1 {where_clause}
        {order_by}
        LIMIT :limit OFFSET :offset
    """

    # 查询总数
    count_sql = f"""
        SELECT COUNT(*) as total
        FROM exam_score_summary ess
        JOIN student s ON ess.student_id = s.id
        JOIN class c ON s.class_id = c.id
        JOIN exam e ON ess.exam_id = e.exam_id
        WHERE 1=1 {where_clause}
    """

    # 执行查询
    result = await session.execute(text(list_sql), params)
    rows = result.fetchall()

    # 转换字段名以匹配前端
    items = []
    for row in rows:
        items.append({
            "id": row.student_id,  # 使用student_id作为id
            "student_id": row.sid,
            "student_name": row.name,
            "class_name": row.class_name,
            "exam_id": row.exam_id,
            "exam_name": row.exam_name,
            "subject": row.subject,
            "semester": row.semester,
            "score": float(row.total_score) if row.total_score is not None else 0.0,
            "rank": row.rank_in_class if row.rank_in_class is not None else 0
        })

    count_result = await session.execute(text(count_sql), params)
    total = count_result.scalar() or 0

    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size
    }

@app.get("/teacher/student-grades/class-exams")
async def get_class_exams(
    class_name: str,
    session: AsyncSession = Depends(get_session)
):
    """
    获取班级考试列表

    根据班级名称查询该班级的所有考试
    """
    # 查询该班级的所有考试
    sql = """
        SELECT DISTINCT
            exam_id,exam_name,subject,semester
        FROM exam
        WHERE class_name = :class_name
    """

    result = await session.execute(text(sql), {"class_name": class_name})
    rows = result.fetchall()

    # 转换为前端需要的格式
    exams = []
    for row in rows:
        exams.append({
            "exam_id": row.exam_id,
            "exam_name": row.exam_name,
            "subject": row.subject,
            "semester": row.semester,
        })

    return exams


@app.get("/teacher/student-grades/statistics")
async def get_grades_statistics(
    class_name: Optional[str] = None,
    exam_name: Optional[str] = None,  # 单个 exam_name
    semester: Optional[str] = None,
    session: AsyncSession = Depends(get_session),
):
    """
    获取成绩统计数据

    支持按班级、考试ID、学期筛选
    """
    # 构建查询条件
    where_conditions = []
    params = {}

    if class_name:
        where_conditions.append("AND c.class_name = :class_name")
        params["class_name"] = class_name

    if exam_name:
        where_conditions.append("AND ess.exam_name = :exam_name")
        params["exam_name"] = exam_name

    if semester:
        where_conditions.append("AND e.semester = :semester")
        params["semester"] = semester

    where_clause = " ".join(where_conditions) if where_conditions else ""

    # 查询统计数据
    sql = f"""
        SELECT
            COUNT(*) as total_count,
            COALESCE(AVG(ess.total_score), 0) as average_score,
            COALESCE(
                COUNT(CASE WHEN ess.total_score >= 60 THEN 1 END) * 100.0 / NULLIF(COUNT(*), 0),
                0
            ) as pass_rate,
            COALESCE(
                COUNT(CASE WHEN ess.total_score >= 90 THEN 1 END) * 100.0 / NULLIF(COUNT(*), 0),
                0
            ) as excellence_rate
        FROM exam_score_summary ess
        JOIN student s ON ess.student_id = s.id
        JOIN class c ON s.class_id = c.id
        JOIN exam e ON ess.exam_name = e.exam_name
        WHERE 1=1 {where_clause}
    """

    result = await session.execute(text(sql), params)
    row = result.fetchone()

    return {
        "total_count": row.total_count if row else 0,
        "average_score": float(row.average_score) if row and row.average_score else 0.0,
        "pass_rate": float(row.pass_rate) if row and row.pass_rate else 0.0,
        "excellence_rate": float(row.excellence_rate) if row and row.excellence_rate else 0.0
    }









@app.post("/teacher/logout")
async def teacher_logout():
    return {"message":"teacher logout!"}

@app.post("/student/logout")
async def teacher_logout():
    return {"message":"student logout!"}

@app.post("/student/login")
async def student_login(
    request: LoginRequest,
    session: AsyncSession = Depends(get_session)
):
    """学生登录"""
    student_query = StudentQuery(session)
    student = await student_query.find_by_sid(request.username)

    if student and await student_query.verify_password(student["id"], request.password):
        return {
            "access_token": f"student_token_{student['id']}",
            "token_type": "bearer",
            "user": {
                "id": student["id"],
                "username": student["sid"],
                "name": student["name"],
                "role": "student"
            }
        }
    raise HTTPException(status_code=401, detail="用户名或密码错误")


# 考试相关请求体模型
class ExamCreate(BaseModel):
    exam_name: str
    description: Optional[str] = None
    semester: str
    subject: str
    class_name: str
    start_time: str
    end_time: Optional[str] = None
    limit_time: int
    total_points: int = 100
    creator_id: Optional[int] = None  # 创建时必填，更新时可选


@app.post("/teacher/exams/create")
async def create_exam(
    request: ExamCreate,
    session: AsyncSession = Depends(get_session)
):
    """教师创建考试"""
    import uuid
    from datetime import datetime

    # 生成唯一的考试编号
    exam_id = f"E_{uuid.uuid4().hex[:12].upper()}"

    # 解析时间字符串为 datetime 对象（北京时间格式：YYYY-MM-DD HH:MM:SS）
    start_time = datetime.strptime(request.start_time, '%Y-%m-%d %H:%M:%S') if request.start_time else None
    end_time = datetime.strptime(request.end_time, '%Y-%m-%d %H:%M:%S') if request.end_time else None

    # 插入考试
    insert_sql = """
        INSERT INTO exam (
            exam_id, exam_name, semester, subject, class_name,
            description, start_time, end_time, limit_time, total_points,
            status, creator_id
        )
        VALUES (
            :exam_id, :exam_name, :semester, :subject, :class_name,
            :description, :start_time, :end_time, :limit_time, :total_points,
            :status, :creator_id
        )
        RETURNING id, exam_id, exam_name, semester, subject, class_name,
                  description, start_time, end_time, limit_time, total_points,
                  status, creator_id
    """

    result = await session.execute(
        text(insert_sql),
        {
            "exam_id": exam_id,
            "exam_name": request.exam_name,
            "semester": request.semester,
            "subject": request.subject,
            "class_name": request.class_name,
            "description": request.description,
            "start_time": start_time,
            "end_time": end_time,
            "limit_time": request.limit_time,
            "total_points": request.total_points,
            "status": "draft",
            "creator_id": request.creator_id
        }
    )
    await session.commit()
    created_exam = result.fetchone()

    return {
        "id": created_exam.id,
        "exam_id": created_exam.exam_id,
        "exam_name": created_exam.exam_name,
        "semester": created_exam.semester,
        "subject": created_exam.subject,
        "class_name": created_exam.class_name,
        "description": created_exam.description,
        "start_time": created_exam.start_time.isoformat() if created_exam.start_time else None,
        "end_time": created_exam.end_time.isoformat() if created_exam.end_time else None,
        "limit_time": created_exam.limit_time,
        "total_points": created_exam.total_points,
        "status": created_exam.status,
        "creator_id": created_exam.creator_id
    }


@app.get("/teacher/exams")
async def get_exams_list(
    teacher_id: Optional[int] = None,
    status: Optional[str] = None,
    page: Optional[int] = 1,
    page_size: Optional[int] = 10,
    session: AsyncSession = Depends(get_session)
):
    """
    获取考试列表（教师端）

    支持的筛选条件：
    - teacher_id: 按考试ID筛选
    - status: 按状态筛选
    - 支持分页查询
    """
    # 计算 offset
    offset = (page - 1) * page_size

    # 构建查询条件和参数
    where_conditions = []
    params = {"limit": page_size, "offset": offset}

    if teacher_id:
        where_conditions.append("AND creator_id = :teacher_id")
        params["teacher_id"] = teacher_id

    if status:
        where_conditions.append("AND status = :status")
        params["status"] = status

    where_clause = " ".join(where_conditions) if where_conditions else ""

    # 查询考试列表
    list_sql = f"""
        SELECT
            id, exam_id, exam_name, semester, subject, class_name,
            description, start_time, end_time, limit_time, total_points,
            status, creator_id
        FROM exam
        WHERE 1=1 {where_clause}
        ORDER BY start_time DESC
        LIMIT :limit OFFSET :offset
    """

    # 查询总数
    count_sql = f"""
        SELECT COUNT(*) as total
        FROM exam
        WHERE 1=1 {where_clause}
    """

    # 执行查询
    result = await session.execute(text(list_sql), params)
    rows = result.fetchall()

    items = []
    for row in rows:
        items.append({
            "id": row.id,
            "exam_id": row.exam_id,
            "exam_name": row.exam_name,
            "semester": row.semester,
            "subject": row.subject,
            "class_name": row.class_name,
            "description": row.description,
            "start_time": row.start_time.isoformat() if row.start_time else None,
            "end_time": row.end_time.isoformat() if row.end_time else None,
            "limit_time": row.limit_time,
            "total_points": row.total_points,
            "status": row.status,
            "creator_id": row.creator_id
        })

    count_result = await session.execute(text(count_sql), {k: v for k, v in params.items() if k not in ["limit", "offset"]})
    total = count_result.scalar() or 0

    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size
    }


@app.get("/teacher/exams/detail/{exam_id}")
async def get_exam_detail(
    exam_id: int,
    session: AsyncSession = Depends(get_session)
):
    """
    获取考试详情（包含题目列表）

    Args:
        exam_id: 考试ID (exam.id)
    """
    # 查询考试基本信息
    exam_sql = """
        SELECT
            id, exam_id, exam_name, semester, subject, class_name,
            description, start_time, end_time, limit_time, total_points,
            status, creator_id
        FROM exam
        WHERE id = :exam_id
    """

    exam_result = await session.execute(text(exam_sql), {"exam_id": exam_id})
    exam_row = exam_result.fetchone()

    if not exam_row:
        raise HTTPException(status_code=404, detail="考试不存在")

    # 查询考试关联的题目
    questions_sql = """
        SELECT
            q.id, q.pid, q.description, q.answer, q.type, q.bank_id, ep.point
        FROM exam_paper ep
        JOIN question q ON ep.question_id = q.id
        WHERE ep.exam_id = :exam_id
        ORDER BY ep.question_id
    """

    questions_result = await session.execute(text(questions_sql), {"exam_id": exam_id})
    question_rows = questions_result.fetchall()

    # 构建题目列表
    import json
    questions = []
    for row in question_rows:
        # 解析 answer JSON 字段
        answer_data = json.loads(row.answer) if row.answer else {}
        questions.append({
            "id": row.id,
            "content": row.description,
            "correct_answer": answer_data.get("correct_answer", ""),
            "type": row.type,
            "points": row.point,
            "options": answer_data.get("options", []),
            "analysis": answer_data.get("analysis", "")
        })

    # 构建返回数据
    return {
        "id": exam_row.id,
        "exam_id": exam_row.exam_id,
        "exam_name": exam_row.exam_name,
        "semester": exam_row.semester,
        "subject": exam_row.subject,
        "class_name": exam_row.class_name,
        "description": exam_row.description,
        "start_time": exam_row.start_time.isoformat() if exam_row.start_time else None,
        "end_time": exam_row.end_time.isoformat() if exam_row.end_time else None,
        "limit_time": exam_row.limit_time,
        "total_points": exam_row.total_points,
        "status": exam_row.status,
        "creator_id": exam_row.creator_id,
        "questions": questions
    }


class AddQuestionsRequest(BaseModel):
    """添加题目到考试的请求"""
    question_ids: List[int]
    question_points: Dict[int, int] = {}  # 题目ID到分值的映射，默认为10分


@app.post("/teacher/exams/{exam_id}/questions")
async def add_questions_to_exam(
    exam_id: int,
    request: AddQuestionsRequest,
    session: AsyncSession = Depends(get_session)
):
    """
    添加题目到考试

    Args:
        exam_id: 考试ID (exam.id)
        request: 包含题目ID列表和分值映射的请求体
    """
    # 获取题目所属的题库ID
    bank_check_sql = """
        SELECT DISTINCT bank_id
        FROM question
        WHERE id = ANY(:question_ids)
    """
    bank_result = await session.execute(
        text(bank_check_sql),
        {"question_ids": request.question_ids}
    )
    bank_row = bank_result.fetchone()

    if not bank_row:
        raise HTTPException(status_code=400, detail="题目不存在")

    bank_id = bank_row[0]

    # 批量插入题目到考试（包含分值）
    insert_sql = """
        INSERT INTO exam_paper (exam_id, question_id, bank_id, point)
        VALUES (:exam_id, :question_id, :bank_id, :point)
        ON CONFLICT (exam_id, bank_id, question_id) DO UPDATE SET point = :point
    """

    added_count = 0
    for question_id in request.question_ids:
        try:
            # 获取题目分值，如果没有指定则默认为10分
            point = request.question_points.get(question_id, 10)
            await session.execute(
                text(insert_sql),
                {"exam_id": exam_id, "question_id": question_id, "bank_id": bank_id, "point": point}
            )
            added_count += 1
        except Exception:
            pass

    await session.commit()

    return {
        "message": f"成功添加 {added_count} 道题目",
        "added_count": added_count
    }


@app.delete("/teacher/exams/{exam_id}/questions/{question_id}")
async def remove_question_from_exam(
    exam_id: int,
    question_id: int,
    session: AsyncSession = Depends(get_session)
):
    """
    从考试中删除题目

    Args:
        exam_id: 考试ID (exam.id)
        question_id: 题目ID
    """
    # 删除题目
    delete_sql = """
        DELETE FROM exam_paper
        WHERE exam_id = :exam_id AND question_id = :question_id
    """

    result = await session.execute(
        text(delete_sql),
        {"exam_id": exam_id, "question_id": question_id}
    )

    await session.commit()

    if result.rowcount == 0:
        raise HTTPException(status_code=404, detail="题目不在该考试中")

    return {"message": "删除成功"}


class UpdateQuestionPointsRequest(BaseModel):
    """批量更新考试题目分值的请求"""
    question_points: Dict[int, int]  # 题目ID到分值的映射


@app.put("/teacher/exams/{exam_id}/questions/points")
async def update_question_points(
    exam_id: int,
    request: UpdateQuestionPointsRequest,
    session: AsyncSession = Depends(get_session)
):
    """
    批量更新考试中题目的分值

    Args:
        exam_id: 考试ID (exam.id)
        request: 包含题目ID到分值映射的请求体
    """
    # 获取该考试中题目的bank_id
    bank_check_sql = """
        SELECT DISTINCT bank_id
        FROM exam_paper
        WHERE exam_id = :exam_id
    """
    bank_result = await session.execute(
        text(bank_check_sql),
        {"exam_id": exam_id}
    )
    bank_row = bank_result.fetchone()

    if not bank_row:
        raise HTTPException(status_code=404, detail="考试中没有题目")

    bank_id = bank_row[0]

    # 批量更新题目分值
    update_sql = """
        UPDATE exam_paper
        SET point = :point
        WHERE exam_id = :exam_id AND question_id = :question_id
    """

    updated_count = 0
    for question_id, point in request.question_points.items():
        result = await session.execute(
            text(update_sql),
            {"exam_id": exam_id, "question_id": question_id, "point": point}
        )
        if result.rowcount > 0:
            updated_count += 1

    await session.commit()

    return {
        "message": f"成功更新 {updated_count} 道题目的分值",
        "updated_count": updated_count
    }

@app.put("/teacher/exams/{exam_id}")
async def update_exam(
    exam_id: int,
    request: ExamCreate,
    session: AsyncSession = Depends(get_session)
):
    """教师更新考试基本信息"""
    from datetime import datetime

    # 解析时间字符串为 datetime 对象（北京时间格式：YYYY-MM-DD HH:MM:SS）
    start_time = datetime.strptime(request.start_time, '%Y-%m-%d %H:%M:%S') if request.start_time else None
    end_time = datetime.strptime(request.end_time, '%Y-%m-%d %H:%M:%S') if request.end_time else None

    # 更新考试基本信息
    update_sql = """
        UPDATE exam
        SET exam_name = :exam_name,
            description = :description,
            semester = :semester,
            subject = :subject,
            class_name = :class_name,
            start_time = :start_time,
            end_time = :end_time,
            limit_time = :limit_time,
            total_points = :total_points
        WHERE id = :exam_id
        RETURNING id, exam_id, exam_name, semester, subject, class_name,
                  description, start_time, end_time, limit_time, total_points,
                  status, creator_id
    """
    result = await session.execute(
        text(update_sql),
        {
            "exam_id": exam_id,
            "exam_name": request.exam_name,
            "description": request.description,
            "semester": request.semester,
            "subject": request.subject,
            "class_name": request.class_name,
            "start_time": start_time,
            "end_time": end_time,
            "limit_time": request.limit_time,
            "total_points": request.total_points
        }
    )
    await session.commit()

    updated_exam = result.fetchone()

    if not updated_exam:
        raise HTTPException(status_code=404, detail="考试不存在")

    return {
        "id": updated_exam.id,
        "exam_id": updated_exam.exam_id,
        "exam_name": updated_exam.exam_name,
        "semester": updated_exam.semester,
        "subject": updated_exam.subject,
        "class_name": updated_exam.class_name,
        "description": updated_exam.description,
        "start_time": updated_exam.start_time.isoformat() if updated_exam.start_time else None,
        "end_time": updated_exam.end_time.isoformat() if updated_exam.end_time else None,
        "limit_time": updated_exam.limit_time,
        "total_points": updated_exam.total_points,
        "status": updated_exam.status,
        "creator_id": updated_exam.creator_id
    }


@app.put("/teacher/exams/{exam_id}/publish")
async def publish_exam(
    exam_id: int,
    session: AsyncSession = Depends(get_session)
):
    """
    发布考试

    将考试状态从 draft 改为 published。
    发布后，后台进程会根据时间自动更新状态：
    - published -> ongoing: 到达开始时间
    - ongoing -> finished: 到达结束时间

    Args:
        exam_id: 考试ID (exam.id)
    """
    from datetime import datetime

    # 检查考试是否存在
    check_sql = """
        SELECT id, exam_id, exam_name, status, start_time, end_time
        FROM exam
        WHERE id = :exam_id
    """
    result = await session.execute(text(check_sql), {"exam_id": exam_id})
    exam = result.fetchone()

    if not exam:
        raise HTTPException(status_code=404, detail="考试不存在")

    # 只有草稿状态可以发布
    if exam.status != "draft":
        raise HTTPException(
            status_code=400,
            detail=f"只有草稿状态的考试可以发布，当前状态: {exam.status}"
        )

    # 检查是否有题目
    questions_check_sql = """
        SELECT COUNT(*) as question_count
        FROM exam_paper
        WHERE exam_id = :exam_id
    """
    result = await session.execute(text(questions_check_sql), {"exam_id": exam_id})
    question_count = result.scalar()

    if question_count == 0:
        raise HTTPException(status_code=400, detail="请先添加题目后再发布考试")

    # 发布考试
    publish_sql = """
        UPDATE exam
        SET status = 'published'
        WHERE id = :exam_id
        RETURNING id, exam_id, exam_name, semester, subject, class_name,
                  description, start_time, end_time, limit_time, total_points,
                  status, creator_id
    """

    result = await session.execute(text(publish_sql), {"exam_id": exam_id})
    await session.commit()
    published_exam = result.fetchone()

    logger.info(f"考试 [{published_exam.exam_name}] (ID: {published_exam.id}) 已发布")

    return {
        "id": published_exam.id,
        "exam_id": published_exam.exam_id,
        "exam_name": published_exam.exam_name,
        "semester": published_exam.semester,
        "subject": published_exam.subject,
        "class_name": published_exam.class_name,
        "description": published_exam.description,
        "start_time": published_exam.start_time.isoformat() if published_exam.start_time else None,
        "end_time": published_exam.end_time.isoformat() if published_exam.end_time else None,
        "limit_time": published_exam.limit_time,
        "total_points": published_exam.total_points,
        "status": published_exam.status,
        "creator_id": published_exam.creator_id
    }