from fastapi import APIRouter, HTTPException, Depends, Header
from pydantic import BaseModel
from typing import Literal, Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from datetime import datetime
import json
import logging

from database import get_session
from database.queries import StudentQuery

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/student", tags=["student"])


# ==================== 工具函数 ====================
def parse_token(authorization: Optional[str]) -> Optional[int]:
    """
    从 Authorization header 解析学生 ID
    格式: Bearer student_token_{student_id}
    """
    if not authorization:
        return None
    if not authorization.startswith("Bearer "):
        return None
    token = authorization[7:]  # 移除 "Bearer " 前缀
    if token.startswith("student_token_"):
        try:
            return int(token.split("_")[-1])
        except (ValueError, IndexError):
            return None
    return None


async def get_current_student(
    authorization: Optional[str] = Header(None),
    session: AsyncSession = Depends(get_session)
) -> dict:
    """
    从 token 获取当前登录学生信息

    用于依赖注入，自动验证身份并返回学生信息
    """
    student_id = parse_token(authorization)
    if not student_id:
        raise HTTPException(status_code=401, detail="未登录或 token 格式错误")

    student_query = StudentQuery(session)
    student = await student_query.find_by_id(student_id)
    if not student:
        raise HTTPException(status_code=401, detail="学生不存在")

    return student


# ==================== 请求体模型 ====================
class LoginRequest(BaseModel):
    username: str
    password: str
    role: Literal["teacher", "student"]


# ==================== 认证相关 ====================
@router.post("/login")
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


@router.post("/logout")
async def student_logout():
    """学生登出"""
    logger.info("学生登出")
    return {
        "code": 200,
        "message": "登出成功",
        "data": None
    }


# ==================== 考试相关 ====================
@router.get("/exams")
async def get_exams(
    current_student: dict = Depends(get_current_student),
    session: AsyncSession = Depends(get_session)
):
    """
    获取学生可参加的考试列表

    业务逻辑：
    1. 根据学生班级筛选考试
    2. 只返回 published、ongoing、finished 状态的考试
    3. 按开始时间排序（最近的在前）
    """
    student_query = StudentQuery(session)
    class_name = await student_query.get_class_name(current_student["id"])

    if not class_name:
        raise HTTPException(status_code=400, detail="学生未分配班级")

    # 查询分配给该班级的考试
    sql = """
        SELECT
            id, exam_id, exam_name, description, semester, subject,
            class_name, start_time, end_time, limit_time, total_points,
            status, creator_id
        FROM exam
        WHERE class_name = :class_name
          AND status IN ('published', 'ongoing', 'finished')
        ORDER BY start_time DESC
    """

    result = await session.execute(text(sql), {"class_name": class_name})
    rows = result.fetchall()

    exams = []
    for row in rows:
        exams.append({
            "id": row.id,
            "exam_id": row.exam_id,
            "exam_name": row.exam_name,
            "description": row.description,
            "semester": row.semester,
            "subject": row.subject,
            "class_name": row.class_name,
            "start_time": row.start_time.isoformat() if row.start_time else None,
            "end_time": row.end_time.isoformat() if row.end_time else None,
            "limit_time": row.limit_time,
            "total_points": row.total_points,
            "status": row.status,
            "creator_id": row.creator_id
        })

    return exams


@router.get("/exams/{exam_id}")
async def get_exam_detail(
    exam_id: int,
    current_student: dict = Depends(get_current_student),
    session: AsyncSession = Depends(get_session)
):
    """
    获取考试详情

    根据当前时间和考试时间，返回不同权限的数据：
    1. 考试开始前：只返回基本信息（考试名称、开始时间、持续时间、结束时间、总分）
    2. 考试进行中（开始时间 <= 当前时间 < 结束时间）：返回基本信息和题目列表
    3. 考试结束后：只返回基本信息

    Args:
        exam_id: 考试ID (exam.id)
    """
    student_query = StudentQuery(session)
    class_name = await student_query.get_class_name(current_student["id"])

    if not class_name:
        raise HTTPException(status_code=400, detail="学生未分配班级")

    # 查询考试基本信息
    exam_sql = """
        SELECT
            id, exam_id, exam_name, description, semester, subject,
            class_name, start_time, end_time, limit_time, total_points,
            status, creator_id
        FROM exam
        WHERE id = :exam_id AND class_name = :class_name
    """

    exam_result = await session.execute(text(exam_sql), {"exam_id": exam_id, "class_name": class_name})
    exam_row = exam_result.fetchone()

    if not exam_row:
        raise HTTPException(status_code=404, detail="考试不存在或无权访问")

    # 构建基本信息响应
    response = {
        "id": exam_row.id,
        "exam_id": exam_row.exam_id,
        "exam_name": exam_row.exam_name,
        "description": exam_row.description,
        "semester": exam_row.semester,
        "subject": exam_row.subject,
        "class_name": exam_row.class_name,
        "start_time": exam_row.start_time.isoformat() if exam_row.start_time else None,
        "end_time": exam_row.end_time.isoformat() if exam_row.end_time else None,
        "limit_time": exam_row.limit_time,
        "total_points": exam_row.total_points,
        "status": exam_row.status,
        "creator_id": exam_row.creator_id
    }

    # 判断当前时间是否在考试进行时间内
    now = datetime.now()
    start_time = exam_row.start_time
    end_time = exam_row.end_time

    # 只有在考试进行中（开始时间 <= 当前时间 < 结束时间）才返回题目
    if start_time and end_time and start_time <= now < end_time:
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
        questions = []
        for row in question_rows:
            # 解析 answer JSON 字段
            answer_data = json.loads(row.answer) if row.answer else {}
            questions.append({
                "id": row.id,
                "pid": row.pid,
                "content": row.description,
                "type": row.type,
                "points": row.point,
                "options": answer_data.get("options", []),
                "bank_id": row.bank_id
            })

        response["questions"] = questions

    return response


@router.post("/exams/{exam_id}/start")
async def start_exam(
    exam_id: int,
    current_student: dict = Depends(get_current_student),
    session: AsyncSession = Depends(get_session)
):
    """
    学生开始考试（创建考试记录）

    验证：
    1. 考试必须存在且属于学生所在班级
    2. 考试必须在进行中（开始时间 <= 当前时间 < 结束时间）
    """
    student_query = StudentQuery(session)
    class_name = await student_query.get_class_name(current_student["id"])

    if not class_name:
        raise HTTPException(status_code=400, detail="学生未分配班级")

    # 查询考试
    exam_sql = """
        SELECT id, exam_id, exam_name, start_time, end_time, status
        FROM exam
        WHERE id = :exam_id AND class_name = :class_name
    """

    exam_result = await session.execute(text(exam_sql), {"exam_id": exam_id, "class_name": class_name})
    exam_row = exam_result.fetchone()

    if not exam_row:
        raise HTTPException(status_code=404, detail="考试不存在或无权访问")

    # 检查考试时间
    now = datetime.now()
    start_time = exam_row.start_time
    end_time = exam_row.end_time

    if not start_time or not end_time:
        raise HTTPException(status_code=400, detail="考试时间未设置")

    if now < start_time:
        raise HTTPException(status_code=400, detail="考试尚未开始")

    if now >= end_time:
        raise HTTPException(status_code=400, detail="考试已结束")

    logger.info(f"学生 [{current_student['name']}] 开始考试 [{exam_row.exam_name}]")

    return {
        "message": "可以开始考试",
        "exam_id": exam_id,
        "exam_name": exam_row.exam_name
    }


@router.post("/exams/{exam_id}/submit")
async def submit_exam(
    exam_id: int,
    request: dict,
    current_student: dict = Depends(get_current_student),
    session: AsyncSession = Depends(get_session)
):
    """
    提交考试答案

    Args:
        exam_id: 考试ID
        request: {"answers": [{"question_id": int, "answer": str}, ...]}
    """
    student_query = StudentQuery(session)
    class_name = await student_query.get_class_name(current_student["id"])

    if not class_name:
        raise HTTPException(status_code=400, detail="学生未分配班级")

    # 查询考试
    exam_sql = """
        SELECT id, exam_id, exam_name, status
        FROM exam
        WHERE id = :exam_id AND class_name = :class_name
    """

    exam_result = await session.execute(text(exam_sql), {"exam_id": exam_id, "class_name": class_name})
    exam_row = exam_result.fetchone()

    if not exam_row:
        raise HTTPException(status_code=404, detail="考试不存在或无权访问")

    # TODO: 实现答案提交逻辑
    # 1. 验证答案格式
    # 2. 保存答题记录
    # 3. 计算分数
    # 4. 更新成绩汇总

    logger.info(f"学生 [{current_student['name']}] 提交考试 [{exam_row.exam_name}]")

    return {
        "message": "提交成功"
    }


@router.get("/exams/{exam_id}/review")
async def get_exam_result(
    exam_id: int,
    current_student: dict = Depends(get_current_student),
    session: AsyncSession = Depends(get_session)
):
    """
    获取考试结果和回顾

    只有考试结束后才能查看
    """
    student_query = StudentQuery(session)
    class_name = await student_query.get_class_name(current_student["id"])

    if not class_name:
        raise HTTPException(status_code=400, detail="学生未分配班级")

    # 查询考试
    exam_sql = """
        SELECT id, exam_id, exam_name, status
        FROM exam
        WHERE id = :exam_id AND class_name = :class_name
    """

    exam_result = await session.execute(text(exam_sql), {"exam_id": exam_id, "class_name": class_name})
    exam_row = exam_result.fetchone()

    if not exam_row:
        raise HTTPException(status_code=404, detail="考试不存在或无权访问")

    # TODO: 实现考试结果查询逻辑
    return {
        "message": "考试结果查询功能待实现"
    }
