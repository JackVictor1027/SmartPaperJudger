from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Literal, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text, func
from contextlib import asynccontextmanager
import logging

from database import init_db, close_db, get_session
from database.queries import TeacherQuery, StudentQuery
from database.queries.teacher import TeacherCreate

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    init_db(echo=False)
    logger.info("Application started")
    yield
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