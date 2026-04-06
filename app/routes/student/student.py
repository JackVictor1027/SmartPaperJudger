from fastapi import APIRouter, HTTPException, Depends, Header
from pydantic import BaseModel
from typing import Literal, Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from datetime import datetime
import json
import logging

from database import get_session
from database.queries import StudentQuery, ExamQuery, CheatingQuery
from app.services.ai_grader import grade_description_question, grade_programming_question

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


class SubmitExamRequest(BaseModel):
    answers: List[dict]  # [{"question_id": int, "answer": str}, ...]


# ==================== 认证相关 ====================
@router.post("/login")
async def student_login(
    request: LoginRequest,
    session: AsyncSession = Depends(get_session)
):
    """学生登录

    支持两种登录方式：
    1. 使用学号（sid）登录
    2. 使用姓名（name）登录
    """
    student_query = StudentQuery(session)

    # 首先尝试用学号查找
    student = await student_query.find_by_sid(request.username)

    # 如果没找到，尝试用姓名查找
    if not student:
        student = await student_query.find_by_name(request.username)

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
    4. 为每个考试添加 submitted 字段，表示当前学生是否已提交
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
        # 检查当前学生是否已提交该考试
        submitted = await student_query.has_submitted_exam(row.exam_id, current_student["id"])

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
            "creator_id": row.creator_id,
            "submitted": submitted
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

    # 检查当前学生是否已提交该考试
    submitted = await student_query.has_submitted_exam(exam_row.exam_id, current_student["id"])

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
        "creator_id": exam_row.creator_id,
        "submitted": submitted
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
                q.id, q.pid, q.description, q.answer, q.type, q.options, q.analysis, q.bank_id, ep.point
            FROM exam_paper ep
            JOIN question q ON ep.question_id = q.id
            WHERE ep.exam_id = :exam_id
        """

        questions_result = await session.execute(text(questions_sql), {"exam_id": exam_id})
        question_rows = questions_result.fetchall()

        # 获取该学生的乱序题目排列
        order_sql = """
            SELECT question_order
            FROM student_paper
            WHERE exam_id = :exam_id AND student_id = :student_id
        """
        order_result = await session.execute(
            text(order_sql),
            {"exam_id": exam_id, "student_id": current_student["id"]},
        )
        order_row = order_result.fetchone()

        # 构建题目字典
        question_map = {}
        for row in question_rows:
            options = json.loads(row.options) if row.options else []
            question_map[row.id] = {
                "id": row.id,
                "pid": row.pid,
                "content": row.description,
                "description": row.description,
                "type": row.type,
                "points": row.point,
                "options": options,
                "answer": row.answer,
                "analysis": row.analysis,
                "bank_id": row.bank_id,
            }

        # 按学生的乱序排列组装题目列表
        questions = []
        if order_row and order_row.question_order:
            try:
                shuffled_ids = json.loads(order_row.question_order)
                for qid in shuffled_ids:
                    if qid in question_map:
                        questions.append(question_map[qid])
                # 补充不在排序中的题目（兼容旧数据）
                for qid in question_map:
                    if qid not in shuffled_ids:
                        questions.append(question_map[qid])
            except (json.JSONDecodeError, TypeError):
                # 如果解析失败，使用默认顺序
                questions = list(question_map.values())
        else:
            # 没有乱序数据的旧考试，使用默认顺序
            questions = list(question_map.values())

        response["questions"] = questions

    return response


# ==================== 评分辅助函数 ====================
async def get_exam_questions_with_answers(session: AsyncSession, exam_id: int) -> dict:
    """
    获取考试的所有题目、分值和正确答案

    返回格式: {question_id: {"point": int, "answer": str, "type": str, "options": list, "analysis": str}}
    """
    sql = """
        SELECT
            q.id as question_id,
            q.answer,
            q.type,
            q.options,
            q.analysis,
            ep.point
        FROM exam_paper ep
        JOIN question q ON ep.question_id = q.id
        WHERE ep.exam_id = :exam_id
        ORDER BY q.id
    """
    result = await session.execute(text(sql), {"exam_id": exam_id})
    rows = result.fetchall()

    questions = {}
    for row in rows:
        # 解析options JSON字段（如果是选择题）
        options = json.loads(row.options) if row.options else []
        questions[row.question_id] = {
            "point": row.point,
            "answer": row.answer,
            "type": row.type,
            "options": options,
            "analysis": row.analysis
        }
    return questions


def compare_answer(student_answer: str, correct_answer: str, question_type: str) -> bool:
    """
    比较学生答案与正确答案（用于客观题自动判分）

    Args:
        student_answer: 学生的答案
        correct_answer: 正确答案
        question_type: 题目类型 (single_choice, multi_choice, short_answer, code)

    Returns:
        bool: 答案是否正确
    """
    if not student_answer or not correct_answer:
        return False

    # 去除首尾空格
    student_answer = student_answer.strip()
    correct_answer = correct_answer.strip()

    if question_type == "multi_choice":
        # 多选题：需要将选项排序后比较（处理 "A,B" vs "B,A" 的情况）
        student_set = set(sorted(student_answer.replace(" ", "").split(",")))
        correct_set = set(sorted(correct_answer.replace(" ", "").split(",")))
        return student_set == correct_set
    elif question_type == "single_choice":
        # 单选题：直接比较
        return student_answer == correct_answer
    else:
        # 简答题、代码题：需要AI阅卷，不自动判分
        return False


async def calculate_and_save_scores(
    session: AsyncSession,
    exam_query: ExamQuery,
    exam_id: str,
    student_id: int,
    student_answers: list[dict],
    questions_data: dict
) -> float:
    """
    计算每题得分并保存到 exam_record 表

    支持4种题型：
    - single_choice: 单选题，自动判分
    - multi_choice: 多选题，自动判分
    - short_answer: 主观简答题，AI阅卷
    - code: 主观编程题，AI阅卷

    Args:
        session: 数据库会话
        exam_query: ExamQuery 实例
        exam_id: 考试ID (exam.exam_id, 字符串)
        student_id: 学生ID
        student_answers: 学生提交的答案 [{"question_id": int, "answer": str}, ...]
        questions_data: 题目数据 {question_id: {"point": int, "answer": str, "type": str, "options": list, "analysis": str}}

    Returns:
        float: 总分
    """
    total_score = 0.0

    # 构建学生答案字典，便于快速查找
    student_answer_dict = {ans["question_id"]: ans.get("answer", "") for ans in student_answers}

    # 遍历所有题目，计算得分
    for question_id, q_data in questions_data.items():
        student_answer = student_answer_dict.get(question_id, "")
        correct_answer = q_data["answer"]  # 参考答案
        point = q_data["point"]
        question_type = q_data["type"]

        # 根据题型计算得分
        if question_type in ["single_choice", "multi_choice"]:
            # 客观题：自动判分
            if compare_answer(student_answer, correct_answer, question_type):
                score = float(point)
            else:
                score = 0.0
        elif question_type == "short_answer":
            # 主观简答题：AI阅卷
            if student_answer.strip():  # 学生有作答才调用AI
                # 获取题目描述
                question_sql = "SELECT description FROM question WHERE id = :question_id"
                q_result = await session.execute(text(question_sql), {"question_id": question_id})
                question_row = q_result.fetchone()
                question_desc = question_row.description if question_row else ""

                # 调用AI阅卷
                ai_result = grade_description_question(
                    question=question_desc,
                    answer=student_answer,
                    reference_answer=correct_answer
                )
                if ai_result.success:
                    # AI阅卷成功，按比例计算得分（AI返回的point是0-100的百分制分数）
                    score = (ai_result.point / 100.0) * float(point)
                    # 确保分数在合法范围内
                    score = max(0.0, min(score, float(point)))
                    # 将AI评语保存到analysis字段
                    if ai_result.review:
                        # 可以在这里保存AI评语到某个地方（如exam_record的扩展字段）
                        pass
                else:
                    # AI阅卷失败，默认给0分
                    score = 0.0
            else:
                score = 0.0
        elif question_type == "code":
            # 主观编程题：AI阅卷
            if student_answer.strip():  # 学生有作答才调用AI
                # 获取题目描述
                question_sql = "SELECT description FROM question WHERE id = :question_id"
                q_result = await session.execute(text(question_sql), {"question_id": question_id})
                question_row = q_result.fetchone()
                question_desc = question_row.description if question_row else ""

                # 调用AI阅卷
                ai_result = grade_programming_question(
                    question=question_desc,
                    answer=student_answer,
                    reference_answer=correct_answer
                )
                if ai_result.success:
                    # AI阅卷成功，按比例计算得分（AI返回的point是0-100的百分制分数）
                    score = (ai_result.point / 100.0) * float(point)
                    # 确保分数在合法范围内
                    score = max(0.0, min(score, float(point)))
                else:
                    # AI阅卷失败，默认给0分
                    score = 0.0
            else:
                score = 0.0
        else:
            score = 0.0

        total_score += score

        # 保存答题记录到 exam_record 表
        await exam_query.submit_answer(
            exam_id=exam_id,
            student_id=student_id,
            question_id=question_id,
            answer=student_answer,
            score=score
        )

    return total_score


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
    request: SubmitExamRequest,
    current_student: dict = Depends(get_current_student),
    session: AsyncSession = Depends(get_session)
):
    """
    提交考试答案

    评分逻辑：
    1. 获取考试的所有题目、分值和正确答案
    2. 比较学生答案与正确答案
    3. 如果答案正确，得分 = 题目分值；否则得分 = 0
    4. 保存每题答题记录到 exam_record 表
    5. 计算总分并更新到 exam_score_summary 表
    6. 计算班级排名

    Args:
        exam_id: 考试ID (exam.id)
        request: {"answers": [{"question_id": int, "answer": str}, ...]}
    """
    student_id = current_student["id"]
    student_query = StudentQuery(session)
    exam_query = ExamQuery(session)

    # 验证班级
    class_name = await student_query.get_class_name(student_id)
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

    # 获取考试的所有题目、分值和正确答案
    questions_data = await get_exam_questions_with_answers(session, exam_id)

    if not questions_data:
        raise HTTPException(status_code=400, detail="考试没有题目")

    # 计算每题得分并保存到 exam_record 表
    total_score = await calculate_and_save_scores(
        session=session,
        exam_query=exam_query,
        exam_id=exam_row.exam_id,  # 使用 exam_id (字符串) 而不是 id
        student_id=student_id,
        student_answers=request.answers,
        questions_data=questions_data
    )

    # 更新成绩汇总表（排名将在考试结束后由后台线程统一计算）
    await exam_query.update_score_summary(
        exam_id=exam_row.exam_id,
        student_id=student_id,
        total_score=total_score,
        rank=None,  # 排名暂不计算，由后台线程在考试结束后统一计算
        feedback_url=None,
        exam_name=exam_row.exam_name
    )

    # 更新学生答卷状态为waiting（等待阅卷）
    await exam_query.update_student_paper_status(exam_id, student_id, "waiting")

    logger.info(f"学生 [{current_student['name']}] 提交考试 [{exam_row.exam_name}]，得分: {total_score}，答卷状态已更新为waiting")

    return {
        "message": "提交成功",
        "total_score": total_score,
        "exam_id": exam_row.exam_id,
        "exam_name": exam_row.exam_name
    }


@router.get("/exams/{exam_id}/review")
async def get_exam_result(
    exam_id: int,
    current_student: dict = Depends(get_current_student),
    session: AsyncSession = Depends(get_session)
):
    """
    获取考试结果和回顾（学生查看自己的答卷详情）

    业务逻辑：
    1. 验证考试存在且属于学生所在班级
    2. 验证答卷状态为 graded（成绩已发布）或 judged（已阅卷）
    3. 返回学生自己的答卷详情，包括题目、答案、得分等信息

    Args:
        exam_id: 考试ID (exam.id)
    """
    student_id = current_student["id"]
    student_query = StudentQuery(session)
    exam_query = ExamQuery(session)

    class_name = await student_query.get_class_name(student_id)

    if not class_name:
        raise HTTPException(status_code=400, detail="学生未分配班级")

    # 查询考试基本信息
    exam_sql = """
        SELECT id, exam_id, exam_name, subject, semester, total_points, status, start_time, end_time
        FROM exam
        WHERE id = :exam_id AND class_name = :class_name
    """

    exam_result = await session.execute(text(exam_sql), {"exam_id": exam_id, "class_name": class_name})
    exam_row = exam_result.fetchone()

    if not exam_row:
        raise HTTPException(status_code=404, detail="考试不存在或无权访问")

    # 检查答卷状态 - 只有 graded 或 judged 状态才能查看
    paper_status = await exam_query.get_student_paper_status(exam_id, student_id)

    if paper_status not in ["graded", "judged"]:
        raise HTTPException(status_code=400, detail=f"答卷尚未阅卷完成，当前状态: {paper_status or '未提交'}")

    # 获取学生信息
    student_info_sql = """
        SELECT sid, name, c.class_name
        FROM student s
        JOIN class c ON s.class_id = c.id
        WHERE s.id = :student_id
    """
    student_result = await session.execute(text(student_info_sql), {"student_id": student_id})
    student_row = student_result.fetchone()

    if not student_row:
        raise HTTPException(status_code=404, detail="学生信息不存在")

    # 获取学生的答题记录
    answers_sql = """
        SELECT
            er.id as record_id,
            er.question_id,
            er.answer as student_answer,
            er.score,
            er.submitted_at,
            q.description as question_description,
            q.type as question_type,
            q.answer as correct_answer,
            q.options,
            q.analysis,
            ep.point as max_point
        FROM exam_record er
        JOIN question q ON er.question_id = q.id
        JOIN exam_paper ep ON ep.exam_id = :exam_id AND ep.question_id = q.id
        WHERE er.exam_id = :exam_code AND er.student_id = :student_id
        ORDER BY q.id
    """

    answers_result = await session.execute(
        text(answers_sql),
        {"exam_id": exam_id, "exam_code": exam_row.exam_id, "student_id": student_id}
    )
    answer_rows = answers_result.fetchall()

    # 构建答题记录列表
    answers = []
    for row in answer_rows:
        # 解析 options JSON 字段（如果是选择题）
        options = json.loads(row.options) if row.options else []

        answers.append({
            "record_id": row.record_id,
            "question_id": row.question_id,
            "student_answer": row.student_answer or "",
            "score": float(row.score) if row.score is not None else 0.0,
            "submitted_at": row.submitted_at.isoformat() if row.submitted_at else None,
            "question_description": row.question_description,
            "question_type": row.question_type,
            "max_point": row.max_point,
            "correct_answer": row.correct_answer,
            "options": options,
            "analysis": row.analysis
        })

    # 计算总分
    total_score = sum(ans["score"] for ans in answers)

    # 返回答卷详情
    return {
        "exam_id": exam_row.id,
        "exam_code": exam_row.exam_id,
        "exam_name": exam_row.exam_name,
        "subject": exam_row.subject,
        "semester": exam_row.semester,
        "total_points": exam_row.total_points,
        "score": total_score,
        "status": exam_row.status,
        "paper_status": paper_status,
        "start_time": exam_row.start_time.isoformat() if exam_row.start_time else None,
        "end_time": exam_row.end_time.isoformat() if exam_row.end_time else None,
        "student_id": student_id,
        "sid": student_row.sid,
        "student_name": student_row.name,
        "class_name": student_row.class_name,
        "answers": answers
    }


@router.get("/records")
async def get_exam_records(
    current_student: dict = Depends(get_current_student),
    session: AsyncSession = Depends(get_session)
):
    """
    获取学生的考试记录列表（包含成绩）

    返回该学生已提交的考试记录，包括考试信息和成绩
    """
    student_id = current_student["id"]

    # 查询学生的考试记录，关联考试信息和答卷状态
    sql = """
        SELECT
            e.id as exam_id,
            e.exam_id as exam_code,
            e.exam_name as exam_title,
            e.subject as exam_subject,
            e.start_time as exam_start_time,
            e.limit_time as exam_duration,
            e.total_points as exam_total_points,
            e.status as exam_status,
            ess.total_score,
            ess.rank_in_class,
            er.submitted_at,
            sp.status as paper_status
        FROM exam_score_summary ess
        JOIN exam e ON ess.exam_id = e.exam_id
        LEFT JOIN (
            SELECT exam_id, student_id, MIN(submitted_at) as submitted_at
            FROM exam_record
            GROUP BY exam_id, student_id
        ) er ON ess.exam_id = er.exam_id AND ess.student_id = er.student_id
        LEFT JOIN student_paper sp ON sp.exam_id = e.id AND sp.student_id = ess.student_id
        WHERE ess.student_id = :student_id
        ORDER BY e.start_time DESC
    """

    result = await session.execute(text(sql), {"student_id": student_id})
    rows = result.fetchall()

    records = []
    for row in rows:
        records.append({
            "id": row.exam_id,  # 使用 exam.id 作为记录ID
            "exam_id": row.exam_id,
            "exam_title": row.exam_title,
            "exam_subject": row.exam_subject,
            "exam_start_time": row.exam_start_time.isoformat() if row.exam_start_time else None,
            "exam_duration": row.exam_duration,
            "exam_total_points": row.exam_total_points,
            "student_id": student_id,
            "submitted_at": row.submitted_at.isoformat() if row.submitted_at else None,
            "score": float(row.total_score) if row.total_score is not None else None,
            "status": row.exam_status,
            "paper_status": row.paper_status  # 添加答卷状态
        })

    return records


# ==================== 作弊记录与申诉 API ====================

class SubmitAppealRequest(BaseModel):
    """提交申诉请求"""
    reason: str


@router.get("/cheats")
async def get_student_cheating_records(
    student: dict = Depends(get_current_student),
    session: AsyncSession = Depends(get_session),
):
    """获取当前学生的作弊记录：用主键 id 查 student 取学号 sid，再按 sid 查作弊记录。"""
    student_query = StudentQuery(session)
    row = await student_query.find_by_id(student["id"])
    if not row or not row.get("sid"):
        raise HTTPException(status_code=401, detail="学生不存在或缺少学号")
    sid = str(row["sid"])
    cheating_query = CheatingQuery(session)
    records = await cheating_query.get_student_cheating_records(sid)
    return {"data": records}


@router.post("/cheats/{record_id}/appeal")
async def submit_appeal(
    record_id: int,
    request: SubmitAppealRequest,
    student: dict = Depends(get_current_student),
    session: AsyncSession = Depends(get_session),
):
    """学生对作弊记录提交申诉"""
    student_id = student["id"]
    sid = str(student["sid"])
    cheating_query = CheatingQuery(session)

    # 查询作弊记录（cheating_record.student_id 存学号 sid）
    from database.base import QueryCondition, QueryOptions
    record = await cheating_query.select_one(
        "cheating_record",
        QueryOptions(conditions=[
            QueryCondition(field="id", value=record_id),
            QueryCondition(field="student_id", value=sid),
        ]),
    )

    if not record:
        raise HTTPException(status_code=404, detail="作弊记录不存在")

    # 检查是否已经申诉过
    existing_appeal = await cheating_query.get_appeal_by_student_exam(
        record["exam_id"], student_id
    )
    if existing_appeal:
        raise HTTPException(status_code=400, detail="您已经提交过申诉，请等待处理结果")

    # 提交申诉
    appeal = await cheating_query.submit_appeal({
        "exam_id": record["exam_id"],
        "student_id": student_id,
        "appeal_text": request.reason,
        "appeal_status": "pending",
    })

    return {
        "id": appeal["id"],
        "cheating_record_id": record_id,
        "student_id": student_id,
        "reason": request.reason,
        "status": "pending",
        "created_at": str(appeal["appeal_time"]) if appeal.get("appeal_time") else "",
    }


@router.post("/behavior-event")
async def report_behavior_event(
    event_data: dict,
    student: dict = Depends(get_current_student),
    session: AsyncSession = Depends(get_session),
):
    """
    接收前端上报的考生行为事件（用于动态监测）

    请求体: { "exam_id": str, "event_type": str, "details": str }
    event_type: tab_switch / window_blur / rapid_answer
    """
    import importlib
    dynamic_detector_mod = importlib.import_module("app.modules.AI-cheating_monitor.dynamic_detector")
    BehaviorEvent = dynamic_detector_mod.BehaviorEvent

    student_id = student["id"]
    exam_id = event_data.get("exam_id")
    event_type = event_data.get("event_type")
    details = event_data.get("details", "")

    if not exam_id or not event_type:
        raise HTTPException(status_code=400, detail="缺少必要参数")

    # 获取全局动态监测器实例
    from services.cheating_monitor import get_dynamic_detector
    detector = get_dynamic_detector()

    if detector:
        event = BehaviorEvent(
            student_id=student_id,
            exam_id=exam_id,
            event_type=event_type,
            timestamp=datetime.now(),
            details=details,
        )
        result = detector.record_event(event)

        if result:
            # 检测到异常，记录到数据库
            try:
                cheating_query = CheatingQuery(session)
                await cheating_query.insert_cheating_record({
                    "exam_id": result.exam_id,
                    "student_id": str(student["sid"]),
                    "capture_time": result.detected_at,
                    "description": result.description,
                    "punishment": "待教师审核",
                    "report_url": result.details,
                })
            except Exception as e:
                logger.error(f"记录动态监测结果失败: {e}")

            return {
                "detected": True,
                "risk_level": result.risk_level,
                "description": result.description,
            }

    return {"detected": False}
