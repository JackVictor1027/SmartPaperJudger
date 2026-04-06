from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Literal, Optional, List, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from datetime import datetime
import json
import uuid
import logging

from database import get_session
from database.queries import TeacherQuery, CheatingQuery
from database.queries.teacher import TeacherCreate
from database.queries.exam import ExamQuery
from app.services.ai_grader import (
    grade_description_question,
    grade_programming_question,
    AIGradingResult,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/teacher", tags=["teacher"])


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
    """创建题目请求模型"""
    bank_id: int
    type: str  # single_choice, multi_choice, short_answer, code
    description: str  # 题目题干
    options: Optional[list[str]] = None  # 选择题选项（仅single_choice和multi_choice需要）
    answer: str  # 参考答案
    analysis: Optional[str] = None  # 解析/AI反馈/评语

    class Config:
        json_schema_extra = {
            "example": {
                "bank_id": 1,
                "type": "single_choice",
                "description": "Python中哪个关键字用于定义函数？",
                "options": ["func", "def", "function", "define"],
                "answer": "B",
                "analysis": "def是Python中定义函数的关键字"
            }
        }


class QuestionUpdate(BaseModel):
    """更新题目请求模型"""
    description: str
    bank_id: int
    type: str  # single_choice, multi_choice, short_answer, code
    options: Optional[list[str]] = None  # 选择题选项
    answer: str  # 参考答案
    analysis: Optional[str] = None  # 解析/AI反馈/评语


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
    creator_id: Optional[int] = None


class AddQuestionsRequest(BaseModel):
    """添加题目到考试的请求"""
    question_ids: List[int]
    question_points: Dict[int, int] = {}  # 题目ID到分值的映射，默认为10分


class UpdateQuestionPointsRequest(BaseModel):
    """批量更新考试题目分值的请求"""
    question_points: Dict[int, int]  # 题目ID到分值的映射


# ==================== 认证相关 ====================
@router.post("/login")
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


@router.post("/logout")
async def teacher_logout():
    """教师登出"""
    logger.info("教师登出")
    return {
        "code": 200,
        "message": "登出成功",
        "data": None
    }


# ==================== 题库相关 ====================
@router.get("/question-banks/list")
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


@router.post("/question-banks/create")
async def create_question_bank(
    request: QuestionBank,
    session: AsyncSession = Depends(get_session)
):
    """教师 创建题库"""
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


@router.delete("/question-banks/{bankId}")
async def delete_question_bank(
    bankId: int,
    session: AsyncSession = Depends(get_session)
):
    teacher_delete = TeacherCreate(session)
    q_bank = await teacher_delete.delete_question_bank(bankId)

    if q_bank:
        return q_bank
    raise HTTPException(status_code=500, detail="删除题库失败")


@router.put("/question-banks/{bankId}")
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


# ==================== 题目相关 ====================
@router.post("/questions/create")
async def create_question(
    request: QuestionCreate,
    session: AsyncSession = Depends(get_session)
):
    """
    教师创建题目

    支持4种题型：
    - single_choice: 单选题（需要options和answer）
    - multi_choice: 多选题（需要options和answer，答案用逗号分隔如"A,B,C"）
    - short_answer: 主观简答题（需要answer和可选analysis）
    - code: 主观编程题（需要answer和可选analysis）
    """
    # 验证题型
    valid_types = ["single_choice", "multi_choice", "short_answer", "code"]
    if request.type not in valid_types:
        raise HTTPException(
            status_code=400,
            detail=f"无效的题型: {request.type}，支持的题型: {', '.join(valid_types)}"
        )

    # 验证选择题必须有选项
    if request.type in ["single_choice", "multi_choice"]:
        if not request.options or len(request.options) != 4:
            raise HTTPException(
                status_code=400,
                detail=f"{request.type}题型必须提供4个选项"
            )

    # 生成唯一的题目编号
    pid = f"Q_{uuid.uuid4().hex[:12].upper()}"

    # 将options序列化为JSON（如果是选择题）
    options_json = json.dumps(request.options, ensure_ascii=False) if request.options else None

    # 插入题目
    insert_sql = """
        INSERT INTO question (pid, description, answer, type, options, analysis, bank_id)
        VALUES (:pid, :description, :answer, :type, :options, :analysis, :bank_id)
        RETURNING id, pid, description, answer, type, options, analysis, bank_id
    """

    result = await session.execute(
        text(insert_sql),
        {
            "pid": pid,
            "description": request.description,
            "answer": request.answer,
            "type": request.type,
            "options": options_json,
            "analysis": request.analysis,
            "bank_id": request.bank_id
        }
    )
    await session.commit()
    created_question = result.fetchone()

    return {
        "id": created_question.id,
        "pid": created_question.pid,
        "bank_id": created_question.bank_id,
        "type": created_question.type,
        "description": created_question.description,
        "options": request.options,
        "answer": request.answer,
        "analysis": request.analysis
    }


@router.get("/question-banks/{bankId}/questions")
async def list_questions(
    bankId: int,
    session: AsyncSession = Depends(get_session)
):
    """获取题库中的所有题目"""
    query_sql = """
        SELECT id, pid, description, answer, type, options, analysis, bank_id
        FROM question
        WHERE bank_id = :bank_id
        ORDER BY id ASC
    """
    result = await session.execute(text(query_sql), {"bank_id": bankId})
    rows = result.fetchall()

    questions = []
    for row in rows:
        # 解析options JSON字段（如果是选择题）
        options = json.loads(row.options) if row.options else []

        questions.append({
            "id": row.id,
            "pid": row.pid,
            "bank_id": row.bank_id,
            "type": row.type,
            "description": row.description,
            "options": options,
            "answer": row.answer,
            "analysis": row.analysis
        })

    return questions


@router.put("/questions/{questionId}")
async def update_question(
    questionId: int,
    request: QuestionUpdate,
    session: AsyncSession = Depends(get_session)
):
    """更新题目信息"""
    # 验证题型
    valid_types = ["single_choice", "multi_choice", "short_answer", "code"]
    if request.type not in valid_types:
        raise HTTPException(
            status_code=400,
            detail=f"无效的题型: {request.type}，支持的题型: {', '.join(valid_types)}"
        )

    # 验证选择题必须有选项
    if request.type in ["single_choice", "multi_choice"]:
        if not request.options or len(request.options) != 4:
            raise HTTPException(
                status_code=400,
                detail=f"{request.type}题型必须提供4个选项"
            )

    # 将options序列化为JSON
    options_json = json.dumps(request.options, ensure_ascii=False) if request.options else None

    # 更新题目
    update_sql = """
        UPDATE question
        SET description = :description, answer = :answer, type = :type, options = :options, analysis = :analysis, bank_id = :bank_id
        WHERE id = :question_id
        RETURNING id, pid, description, answer, type, options, analysis, bank_id
    """

    result = await session.execute(
        text(update_sql),
        {
            "question_id": questionId,
            "description": request.description,
            "answer": request.answer,
            "type": request.type,
            "options": options_json,
            "analysis": request.analysis,
            "bank_id": request.bank_id
        }
    )
    await session.commit()
    updated_question = result.fetchone()

    if not updated_question:
        raise HTTPException(status_code=404, detail="题目不存在")

    return {
        "id": updated_question.id,
        "pid": updated_question.pid,
        "bank_id": updated_question.bank_id,
        "type": updated_question.type,
        "description": updated_question.description,
        "options": request.options,
        "answer": request.answer,
        "analysis": request.analysis
    }


@router.delete("/questions/{questionId}")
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


# ==================== 学生成绩相关 ====================
@router.get("/student-grades")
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


@router.get("/student-grades/class-exams")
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


@router.get("/student-grades/statistics")
async def get_grades_statistics(
    class_name: Optional[str] = None,
    exam_name: Optional[str] = None,
    semester: Optional[str] = None,
    session: AsyncSession = Depends(get_session)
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


# ==================== 考试相关 ====================
@router.post("/exams/create")
async def create_exam(
    request: ExamCreate,
    session: AsyncSession = Depends(get_session)
):
    """教师创建考试"""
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


@router.get("/exams")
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


@router.get("/exams/detail/{exam_id}")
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
            q.id, q.pid, q.description, q.answer, q.type, q.options, q.analysis, q.bank_id, ep.point
        FROM exam_paper ep
        JOIN question q ON ep.question_id = q.id
        WHERE ep.exam_id = :exam_id
        ORDER BY ep.question_id
    """

    questions_result = await session.execute(text(questions_sql), {"exam_id": exam_id})
    question_rows = questions_result.fetchall()

    # 构建题目列表
    questions = []
    for row in question_rows:
        # 解析 options JSON 字段
        options = json.loads(row.options) if row.options else []
        questions.append({
            "id": row.id,
            "description": row.description,
            "content": row.description,
            "answer": row.answer,
            "type": row.type,
            "points": row.point,
            "options": options,
            "analysis": row.analysis or ""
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


@router.post("/exams/{exam_id}/questions")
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


@router.delete("/exams/{exam_id}/questions/{question_id}")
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


@router.put("/exams/{exam_id}/questions/points")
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


@router.put("/exams/{exam_id}")
async def update_exam(
    exam_id: int,
    request: ExamCreate,
    session: AsyncSession = Depends(get_session)
):
    """教师更新考试基本信息"""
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


@router.put("/exams/{exam_id}/publish")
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

    同时为班级中所有学生创建student_paper记录，默认状态为answering。

    Args:
        exam_id: 考试ID (exam.id)
    """
    # 检查考试是否存在
    check_sql = """
        SELECT id, exam_id, exam_name, status, start_time, end_time, class_name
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
    published_exam = result.fetchone()

    # 为班级中所有学生创建student_paper记录
    exam_query = ExamQuery(session)
    await exam_query.create_student_papers(published_exam.id, published_exam.class_name)

    await session.commit()

    logger.info(f"考试 [{published_exam.exam_name}] (ID: {published_exam.id}) 已发布，已为班级 {published_exam.class_name} 创建学生答卷记录")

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


@router.delete("/exams/{exam_id}")
async def delete_exam(
    exam_id: int,
    session: AsyncSession = Depends(get_session)
):
    """
    删除考试

    会级联删除以下数据：
    - exam_record: 考试答题记录
    - exam_score_summary: 成绩汇总
    - exam_paper: 试卷题目关联

    Args:
        exam_id: 考试ID (exam.id)
    """
    # 检查考试是否存在
    check_sql = """
        SELECT id, exam_id, exam_name, status
        FROM exam
        WHERE id = :exam_id
    """
    result = await session.execute(text(check_sql), {"exam_id": exam_id})
    exam = result.fetchone()

    if not exam:
        raise HTTPException(status_code=404, detail="考试不存在")

    teacher_delete = TeacherCreate(session)
    deleted_exam = await teacher_delete.delete_exam(exam_id)

    if deleted_exam:
        logger.info(f"考试 [{exam.exam_name}] (ID: {exam.id}) 已删除")
        return {"message": "删除成功"}
    raise HTTPException(status_code=500, detail="删除考试失败")

# ==================== 数据统计相关 ====================
@router.get("/dashboard/stats")
async def get_dashboard_stats(
    session: AsyncSession = Depends(get_session)
):
    """
    获取教师控制台统计数据

    返回：
    - total_exams: 考试总数（所有状态）
    - total_students: 学生总数
    - graded_papers: 已批改试卷数（status为graded或judged）
    - pending_papers: 待批改试卷数（status为waiting）
    """
    # 获取考试总数
    exams_sql = "SELECT COUNT(*) as total FROM exam"
    exams_result = await session.execute(text(exams_sql))
    total_exams = exams_result.scalar() or 0

    # 获取学生总数
    students_sql = "SELECT COUNT(*) as total FROM student"
    students_result = await session.execute(text(students_sql))
    total_students = students_result.scalar() or 0

    # 获取已批改试卷数（status为graded或judged）
    graded_sql = """
        SELECT COUNT(*) as total
        FROM student_paper
        WHERE status IN ('graded', 'judged')
    """
    graded_result = await session.execute(text(graded_sql))
    graded_papers = graded_result.scalar() or 0

    # 获取待批改试卷数（status为waiting）
    pending_sql = """
        SELECT COUNT(*) as total
        FROM student_paper
        WHERE status = 'waiting'
    """
    pending_result = await session.execute(text(pending_sql))
    pending_papers = pending_result.scalar() or 0

    return {
        "total_exams": total_exams,
        "total_students": total_students,
        "graded_papers": graded_papers,
        "pending_papers": pending_papers
    }


@router.get("/analytics/exams")
async def get_finished_exams(
    class_name: Optional[str] = None,
    semester: Optional[str] = None,
    session: AsyncSession = Depends(get_session)
):
    """
    获取已完成的考试列表

    用于统计页面的考试选择下拉框
    只返回 finished 状态的考试
    """
    # 构建查询条件
    where_conditions = ["AND e.status = 'finished'"]
    params = {}

    if class_name:
        where_conditions.append("AND e.class_name = :class_name")
        params["class_name"] = class_name

    if semester:
        where_conditions.append("AND e.semester = :semester")
        params["semester"] = semester

    where_clause = " ".join(where_conditions)

    sql = f"""
        SELECT e.id, e.exam_id, e.exam_name, e.class_name, e.semester,
               e.subject, e.start_time, e.end_time
        FROM exam e
        WHERE 1=1 {where_clause}
        ORDER BY e.start_time DESC
    """

    result = await session.execute(text(sql), params)
    rows = result.fetchall()

    exams = []
    for row in rows:
        exams.append({
            "id": row.id,
            "exam_id": row.exam_id,
            "exam_name": row.exam_name,
            "class_name": row.class_name,
            "semester": row.semester,
            "subject": row.subject,
            "start_time": row.start_time.isoformat() if row.start_time else None,
            "end_time": row.end_time.isoformat() if row.end_time else None
        })

    return exams


@router.get("/analytics")
async def get_analytics(
    exam_id: Optional[int] = None,
    class_name: Optional[str] = None,
    semester: Optional[str] = None,
    session: AsyncSession = Depends(get_session)
):
    """
    获取数据统计分析

    业务逻辑：
    1. 如果提供了 exam_id，则基于该场考试计算统计数据
    2. 否则根据班级和学期查询该班级的所有已完成考试，然后基于这些考试计算统计数据
    """
    # 构建查询条件 - 查询已完成的考试
    where_conditions = ["AND e.status = 'finished'"]
    exam_params = {}

    if exam_id:
        # 如果指定了考试ID，只查询该考试
        where_conditions.append("AND e.id = :exam_id")
        exam_params["exam_id"] = exam_id
    else:
        # 否则根据班级和学期筛选
        if class_name:
            where_conditions.append("AND e.class_name = :class_name")
            exam_params["class_name"] = class_name

        if semester:
            where_conditions.append("AND e.semester = :semester")
            exam_params["semester"] = semester

    exam_where_clause = " ".join(where_conditions)

    # 先获取符合条件的考试列表
    exam_list_sql = f"""
        SELECT e.id, e.exam_id, e.exam_name, e.class_name, e.semester,
               e.subject, e.start_time
        FROM exam e
        WHERE 1=1 {exam_where_clause}
        ORDER BY e.start_time DESC
    """
    result = await session.execute(text(exam_list_sql), exam_params)
    exam_rows = result.fetchall()

    if not exam_rows:
        # 没有符合条件的考试，返回空数据
        return {
            "overview": {
                "total_exams": 0,
                "total_students": 0,
                "average_score": 0.0,
                "pass_rate": 0.0
            },
            "score_distribution": [],
            "score_trend": [],
            "question_accuracy": [],
            "class_participation": []
        }

    # 获取考试ID列表
    exam_ids = [row.exam_id for row in exam_rows]

    # 1. 获取概览数据
    overview_sql = """
        SELECT
            COUNT(DISTINCT e.id) as total_exams,
            COUNT(DISTINCT ess.student_id) as total_students,
            COALESCE(AVG(ess.total_score), 0) as average_score,
            COALESCE(
                COUNT(CASE WHEN ess.total_score >= 60 THEN 1 END) * 100.0 / NULLIF(COUNT(*), 0),
                0
            ) as pass_rate
        FROM exam e
        LEFT JOIN exam_score_summary ess ON e.exam_id = ess.exam_id
        WHERE e.exam_id = ANY(:exam_ids)
    """
    result = await session.execute(text(overview_sql), {"exam_ids": exam_ids})
    overview_row = result.fetchone()

    # 2. 获取成绩分布
    distribution_sql = """
        SELECT score_range, counts FROM (
            SELECT
                CASE
                    WHEN ess.total_score >= 90 THEN '90-100'
                    WHEN ess.total_score >= 80 THEN '80-89'
                    WHEN ess.total_score >= 70 THEN '70-79'
                    WHEN ess.total_score >= 60 THEN '60-69'
                    ELSE '0-59'
                END as score_range,
                COUNT(*) as counts
            FROM exam_score_summary ess
            WHERE ess.exam_id = ANY(:exam_ids) AND ess.total_score IS NOT NULL
            GROUP BY
                CASE
                    WHEN ess.total_score >= 90 THEN '90-100'
                    WHEN ess.total_score >= 80 THEN '80-89'
                    WHEN ess.total_score >= 70 THEN '70-79'
                    WHEN ess.total_score >= 60 THEN '60-69'
                    ELSE '0-59'
                END
        ) AS t
        ORDER BY
            CASE score_range
                WHEN '90-100' THEN 1
                WHEN '80-89' THEN 2
                WHEN '70-79' THEN 3
                WHEN '60-69' THEN 4
                ELSE 5
            END
    """
    result = await session.execute(text(distribution_sql), {"exam_ids": exam_ids})
    distribution_rows = result.fetchall()
    score_distribution = [{"range": row.score_range, "count": row.counts} for row in distribution_rows]

    # 3. 获取成绩趋势（当有多场考试时）
    trend_sql = """
        SELECT
            TO_CHAR(e.start_time, 'YYYY-MM-DD') as date,
            e.exam_name,
            COALESCE(AVG(ess.total_score), 0) as average_score
        FROM exam e
        LEFT JOIN exam_score_summary ess ON e.exam_id = ess.exam_id
        WHERE e.exam_id = ANY(:exam_ids) AND e.start_time IS NOT NULL
        GROUP BY e.start_time, e.exam_name, date
        ORDER BY e.start_time ASC
    """
    result = await session.execute(text(trend_sql), {"exam_ids": exam_ids})
    trend_rows = result.fetchall()
    score_trend = [
        {
            "date": row.date,
            "exam_name": row.exam_name,
            "average_score": float(row.average_score)
        }
        for row in trend_rows
    ]

    # 4. 获取题目正确率（按题目类型分组）
    accuracy_sql = """
        SELECT
            q.type as question_type,
            COALESCE(AVG(
                CASE
                    WHEN er.answer = q.answer THEN 100.0
                    ELSE 0.0
                END
            ), 0) as accuracy
        FROM exam e
        JOIN exam_paper ep ON e.id = ep.exam_id
        JOIN question q ON ep.question_id = q.id
        LEFT JOIN exam_record er ON e.exam_id = er.exam_id AND q.id = er.question_id
        WHERE e.exam_id = ANY(:exam_ids)
        GROUP BY q.type
    """
    result = await session.execute(text(accuracy_sql), {"exam_ids": exam_ids})
    accuracy_rows = result.fetchall()
    question_accuracy = [
        {"question_type": row.question_type, "accuracy": float(row.accuracy)}
        for row in accuracy_rows
    ]

    # 5. 获取班级参与率
    participation_sql = """
        SELECT
            c.class_name,
            COALESCE(
                COUNT(DISTINCT er.student_id) * 100.0 / NULLIF(
                    (SELECT COUNT(*) FROM student s2 WHERE s2.class_id = c.id), 0
                ),
                0
            ) as participation_rate
        FROM exam e
        JOIN class c ON e.class_name = c.class_name
        LEFT JOIN exam_record er ON e.exam_id = er.exam_id
        WHERE e.exam_id = ANY(:exam_ids)
        GROUP BY c.class_name, c.id
        ORDER BY participation_rate DESC
    """
    result = await session.execute(text(participation_sql), {"exam_ids": exam_ids})
    participation_rows = result.fetchall()
    class_participation = [
        {"class_name": row.class_name, "participation_rate": float(row.participation_rate)}
        for row in participation_rows
    ]

    return {
        "overview": {
            "total_exams": overview_row.total_exams if overview_row else 0,
            "total_students": overview_row.total_students if overview_row else 0,
            "average_score": float(overview_row.average_score) if overview_row and overview_row.average_score else 0.0,
            "pass_rate": float(overview_row.pass_rate) if overview_row and overview_row.pass_rate else 0.0
        },
        "score_distribution": score_distribution,
        "score_trend": score_trend,
        "question_accuracy": question_accuracy,
        "class_participation": class_participation
    }


# ==================== 阅卷相关 ====================

class GradingScoreRequest(BaseModel):
    """阅卷评分请求"""
    student_id: int
    scores: List[Dict[str, float]]  # [{"question_id": int, "score": float}, ...]


class AIGradingRequest(BaseModel):
    """AI阅卷请求"""
    question_id: int
    question_type: str  # "description" 或 "programming"
    question: str
    student_answer: str
    reference_answer: str
    scoring_points: Optional[List[str]] = None
    test_cases: Optional[List[Dict[str, Any]]] = None


@router.get("/exams/{exam_id}/grading")
async def get_grading_list(
    exam_id: int,
    status: Optional[str] = None,
    session: AsyncSession = Depends(get_session)
):
    """
    获取待阅卷的学生答卷列表

    Args:
        exam_id: 考试ID (exam.id)
        status: 答卷状态筛选 (可选: answering, waiting, judged, graded)

    返回：
        - paper_id: 答卷ID
        - exam_id: 考试ID
        - student_id: 学生ID
        - status: 答卷状态
        - sid: 学号
        - student_name: 学生姓名
        - class_name: 班级名称
    """
    # 检查考试是否存在
    check_sql = "SELECT id, exam_id, exam_name, class_name FROM exam WHERE id = :exam_id"
    result = await session.execute(text(check_sql), {"exam_id": exam_id})
    exam = result.fetchone()

    if not exam:
        raise HTTPException(status_code=404, detail="考试不存在")

    exam_query = ExamQuery(session)
    papers = await exam_query.get_student_papers_for_grading(exam_id, status=status)

    return {
        "exam_id": exam.exam_id,
        "exam_name": exam.exam_name,
        "class_name": exam.class_name,
        "papers": papers
    }


@router.get("/exams/{exam_id}/grading/{student_id}")
async def get_student_paper(
    exam_id: int,
    student_id: int,
    session: AsyncSession = Depends(get_session)
):
    """
    获取学生答卷详情（含题目和答案）

    Args:
        exam_id: 考试ID (exam.id)
        student_id: 学生ID

    返回：
        - paper_id: 答卷ID
        - exam_id: 考试ID
        - student_id: 学生ID
        - status: 答卷状态
        - sid: 学号
        - student_name: 学生姓名
        - class_name: 班级名称
        - exam_name: 考试名称
        - subject: 科目
        - total_points: 总分
        - answers: 答题记录列表
            - record_id: 记录ID
            - question_id: 题目ID
            - student_answer: 学生答案
            - score: 得分
            - submitted_at: 提交时间
            - question_description: 题目描述
            - question_type: 题目类型
            - max_point: 题目满分
            - correct_answer: 正确答案
    """
    exam_query = ExamQuery(session)
    paper_detail = await exam_query.get_student_paper_detail(exam_id, student_id)

    if not paper_detail:
        raise HTTPException(status_code=404, detail="学生答卷不存在")

    return paper_detail


@router.put("/exams/{exam_id}/grading")
async def submit_grading_scores(
    exam_id: int,
    request: GradingScoreRequest,
    session: AsyncSession = Depends(get_session)
):
    """
    提交阅卷评分

    业务逻辑：
    1. 更新学生主观题得分到 exam_record 表
    2. 更新 student_paper 状态为 judged（阅卷完毕）
    3. 重新计算总分并更新到 exam_score_summary 表

    注意：
    - 只有 waiting 状态的答卷允许评分
    - 客观题（选择题等）通常由系统自动评分，教师可以调整

    Args:
        exam_id: 考试ID (exam.id)
        request: {
            "student_id": int,
            "scores": [{"question_id": int, "score": float}, ...]
        }
    """
    exam_query = ExamQuery(session)

    # 检查答卷状态
    paper_status = await exam_query.get_student_paper_status(exam_id, request.student_id)

    if not paper_status:
        raise HTTPException(status_code=404, detail="学生答卷不存在")

    if paper_status != "waiting":
        raise HTTPException(
            status_code=400,
            detail=f"只有等待阅卷状态的答卷允许评分，当前状态: {paper_status}"
        )

    # 获取考试的 exam_id (字符串)
    exam_info_sql = "SELECT exam_id FROM exam WHERE id = :id"
    result = await session.execute(text(exam_info_sql), {"id": exam_id})
    exam_info = result.fetchone()

    if not exam_info:
        raise HTTPException(status_code=404, detail="考试不存在")

    exam_id_str = exam_info.exam_id

    # 批量更新题目得分
    await exam_query.batch_update_scores(
        exam_id=exam_id_str,
        student_id=request.student_id,
        scores=request.scores
    )

    # 重新计算总分
    recalculate_sql = """
        SELECT COALESCE(SUM(score), 0) as total_score
        FROM exam_record
        WHERE exam_id = :exam_id AND student_id = :student_id
    """
    result = await session.execute(
        text(recalculate_sql),
        {"exam_id": exam_id_str, "student_id": request.student_id}
    )
    new_total_score = result.scalar() or 0.0

    # 更新成绩汇总
    await exam_query.update_score_summary(
        exam_id=exam_id_str,
        student_id=request.student_id,
        total_score=float(new_total_score),
        rank=None,  # 排名暂不更新
        exam_name=None,
        feedback_url=None
    )

    # 更新答卷状态为 graded（已评分）
    await exam_query.update_student_paper_status(exam_id, request.student_id, "graded")

    logger.info(f"教师完成学生ID [{request.student_id}] 在考试 [{exam_id}] 的阅卷，新总分: {new_total_score}")

    return {
        "message": "阅卷完成",
        "student_id": request.student_id,
        "total_score": float(new_total_score),
        "status": "graded"
    }


# ==================== AI阅卷相关 ====================

@router.post("/ai-grade")
async def ai_grade_question(request: AIGradingRequest):
    """
    使用AI对主观题进行评分

    支持两种题型：
    - description: 主观解答题（基于语义相似度和内容完整性评分）
    - programming: 主观编程题（基于代码执行和静态分析评分）

    Args:
        request: {
            "question_id": int,
            "question_type": str,  # "description" 或 "programming"
            "question": str,  # 题目内容
            "student_answer": str,  # 学生答案
            "reference_answer": str,  # 参考答案
            "scoring_points": List[str],  # 评分要点（可选）
            "test_cases": List[Dict],  # 测试用例（编程题，可选）
        }

    Returns:
        {
            "success": bool,
            "point": float,  # 0-100分
            "review": str,  # AI评语
            "details": Dict,  # 各维度详细得分
            "error_message": str  # 错误信息（如果有）
        }
    """
    try:
        # 根据题型调用不同的评分函数
        if request.question_type == "description":
            result = grade_description_question(
                question=request.question,
                answer=request.student_answer,
                reference_answer=request.reference_answer,
                scoring_points=request.scoring_points,
            )
        elif request.question_type == "programming":
            result = grade_programming_question(
                question=request.question,
                answer=request.student_answer,
                reference_answer=request.reference_answer,
                test_cases=request.test_cases,
                scoring_points=request.scoring_points,
            )
        else:
            return {
                "success": False,
                "point": 0.0,
                "review": "",
                "details": {},
                "error_message": f"不支持的题型: {request.question_type}"
            }

        logger.info(
            f"AI评分完成 - 题目ID: {request.question_id}, "
            f"题型: {request.question_type}, 得分: {result.point}"
        )

        return result.to_dict()

    except Exception as e:
        logger.error(f"AI评分失败: {str(e)}", exc_info=True)
        return {
            "success": False,
            "point": 0.0,
            "review": "",
            "details": {},
            "error_message": f"AI评分服务异常: {str(e)}"
        }


@router.post("/ai-grade/batch")
async def ai_grade_questions_batch(requests: List[AIGradingRequest]):
    """
    批量使用AI对主观题进行评分

    Args:
        requests: AI阅卷请求列表

    Returns:
        {
            "results": List[Dict],  # 评分结果列表
            "total_count": int,  # 总数
            "success_count": int,  # 成功数
            "failed_count": int,  # 失败数
        }
    """
    results = []
    success_count = 0
    failed_count = 0

    for req in requests:
        try:
            # 根据题型调用不同的评分函数
            if req.question_type == "description":
                result = grade_description_question(
                    question=req.question,
                    answer=req.student_answer,
                    reference_answer=req.reference_answer,
                    scoring_points=req.scoring_points,
                )
            elif req.question_type == "programming":
                result = grade_programming_question(
                    question=req.question,
                    answer=req.student_answer,
                    reference_answer=req.reference_answer,
                    test_cases=req.test_cases,
                    scoring_points=req.scoring_points,
                )
            else:
                result = AIGradingResult(
                    success=False,
                    point=0.0,
                    review="",
                    error_message=f"不支持的题型: {req.question_type}"
                )

            result_dict = result.to_dict()
            result_dict["question_id"] = req.question_id
            results.append(result_dict)

            if result.success:
                success_count += 1
            else:
                failed_count += 1

        except Exception as e:
            logger.error(f"AI评分失败 (题目ID: {req.question_id}): {str(e)}", exc_info=True)
            results.append({
                "question_id": req.question_id,
                "success": False,
                "point": 0.0,
                "review": "",
                "details": {},
                "error_message": f"AI评分服务异常: {str(e)}"
            })
            failed_count += 1

    logger.info(
        f"AI批量评分完成 - 总数: {len(requests)}, "
        f"成功: {success_count}, 失败: {failed_count}"
    )

    return {
        "results": results,
        "total_count": len(requests),
        "success_count": success_count,
        "failed_count": failed_count
    }


# ==================== 作弊监测相关 API ====================

class HandleAppealRequest(BaseModel):
    """处理申诉请求"""
    approved: bool
    reason: str


@router.get("/cheating-records")
async def get_cheating_records(
    page: int = 1,
    page_size: int = 10,
    exam_id: Optional[str] = None,
    session: AsyncSession = Depends(get_session),
):
    """获取作弊记录列表（教师端，分页）"""
    cheating_query = CheatingQuery(session)
    result = await cheating_query.get_cheating_records(
        exam_id=exam_id,
        page=page,
        page_size=page_size,
    )
    return result


@router.delete("/cheating-records/{record_id}")
async def delete_cheating_record(
    record_id: int,
    session: AsyncSession = Depends(get_session),
):
    """删除作弊记录"""
    cheating_query = CheatingQuery(session)
    await cheating_query.delete_cheating_record(record_id)
    return {"message": "删除成功"}


@router.post("/cheating-records/{record_id}/appeal")
async def handle_appeal(
    record_id: int,
    request: HandleAppealRequest,
    session: AsyncSession = Depends(get_session),
):
    """教师处理学生申诉"""
    # 先获取作弊记录以拿到 exam_id 和 student_id
    cheating_query = CheatingQuery(session)

    # 查询作弊记录
    from database.base import QueryCondition, QueryOptions
    record = await cheating_query.select_one(
        "cheating_record",
        QueryOptions(conditions=[
            QueryCondition(field="id", value=record_id),
        ]),
    )

    if not record:
        raise HTTPException(status_code=404, detail="作弊记录不存在")

    exam_id = record["exam_id"]
    student_id = record["student_id"]

    ok = await cheating_query.handle_appeal(
        exam_id=exam_id,
        student_id=student_id,
        approved=request.approved,
        reason=request.reason,
    )
    if not ok:
        raise HTTPException(
            status_code=400,
            detail="无法根据作弊记录关联到学生，申诉处理失败",
        )

    return {
        "message": "申诉已通过" if request.approved else "申诉已驳回",
        "record_id": record_id,
        "approved": request.approved,
    }
