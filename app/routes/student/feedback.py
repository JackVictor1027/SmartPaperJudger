"""
个性化学习反馈 API 路由模块

提供学生端个性化学习反馈相关的 API：
- 获取反馈记录列表
- 生成个性化反馈
- 下载反馈 PDF
"""

from fastapi import APIRouter, HTTPException, Depends, Header
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional
import os
import logging

from database import get_session
from database.queries.feedback import FeedbackQuery
from app.services.feedback_generator import generate_feedback_markdown
from app.services.pdf_generator import generate_pdf, FEEDBACK_ROOT

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/student/feedback", tags=["student-feedback"])


def _parse_student_token(authorization: Optional[str]) -> Optional[int]:
    """从 Authorization header 解析学生 ID"""
    if not authorization:
        return None
    if not authorization.startswith("Bearer "):
        return None
    token = authorization[7:]
    if token.startswith("student_token_"):
        try:
            return int(token.split("_")[-1])
        except (ValueError, IndexError):
            return None
    return None


async def _get_current_student(
    authorization: Optional[str] = Header(None),
    session: AsyncSession = Depends(get_session)
) -> dict:
    """从 token 获取当前登录学生信息"""
    student_id = _parse_student_token(authorization)
    if not student_id:
        raise HTTPException(status_code=401, detail="未登录或 token 格式错误")

    feedback_query = FeedbackQuery(session)
    student = await feedback_query.get_student_info(student_id)
    if not student:
        raise HTTPException(status_code=401, detail="学生不存在")

    student["id"] = student_id
    return student


@router.get("/records")
async def get_feedback_records(
    current_student: dict = Depends(_get_current_student),
    session: AsyncSession = Depends(get_session)
):
    """
    获取当前学生的反馈记录列表

    返回该学生所有已阅卷完成的考试，并标注是否已生成个性化反馈。
    """
    student_id = current_student["id"]
    feedback_query = FeedbackQuery(session)

    # 获取所有已阅卷的考试
    graded_exams = await feedback_query.get_student_graded_exams(student_id)

    records = []
    for exam in graded_exams:
        records.append({
            "id": exam["exam_table_id"],
            "exam_id": exam["exam_id"],
            "exam_title": exam["exam_name"],
            "exam_subject": exam.get("subject"),
            "exam_time": exam["start_time"].isoformat() if exam.get("start_time") else None,
            "has_feedback": exam.get("has_feedback", False),
            "feedback_url": exam.get("feedback_url"),
        })

    return {"data": records}


@router.post("/{exam_id}/generate")
async def generate_feedback(
    exam_id: str,
    current_student: dict = Depends(_get_current_student),
    session: AsyncSession = Depends(get_session)
):
    """
    为指定考试生成个性化学习反馈

    流程：
    1. 检查该考试的答卷是否已阅卷完成
    2. 获取学生答题详情和参考答案
    3. 生成 Markdown 格式的反馈内容
    4. 转换为 PDF 并保存
    5. 在数据库中记录反馈信息
    """
    student_id = current_student["id"]
    student_sid = current_student["sid"]
    student_name = current_student["name"]
    class_name = current_student["class_name"]

    feedback_query = FeedbackQuery(session)

    # 检查是否已经生成过反馈（如果已有，则删除旧记录以便重新生成）
    existing = await feedback_query.find_by_sid_and_exam(student_sid, exam_id)
    if existing:
        # 删除旧的 PDF 文件
        old_path = existing["url"]
        if os.path.exists(old_path):
            os.remove(old_path)
        # 删除数据库记录
        await feedback_query.delete_feedback(student_sid, exam_id)

    # 获取答题详情
    answers = await feedback_query.get_student_exam_answers(exam_id, student_id)
    if not answers:
        raise HTTPException(status_code=404, detail="未找到该考试的答题记录")

    # 获取考试信息和班级排名信息
    from sqlalchemy import text

    # 获取考试信息
    exam_sql = """
        SELECT e.exam_id, e.exam_name, e.subject, e.start_time, e.end_time, e.total_points,
               ess.total_score, ess.rank_in_class
        FROM exam e
        JOIN exam_score_summary ess ON ess.exam_id = e.exam_id AND ess.student_id = :student_id
        WHERE e.exam_id = :exam_id
    """
    result = await session.execute(text(exam_sql), {
        "student_id": student_id, "exam_id": exam_id
    })
    exam_row = result.fetchone()

    if not exam_row:
        raise HTTPException(status_code=404, detail="未找到考试信息或成绩记录")

    # 检查答卷状态
    paper_sql = """
        SELECT sp.status
        FROM student_paper sp
        JOIN exam e ON sp.exam_id = e.id
        WHERE e.exam_id = :exam_id AND sp.student_id = :student_id
    """
    paper_result = await session.execute(text(paper_sql), {
        "exam_id": exam_id, "student_id": student_id
    })
    paper_row = paper_result.fetchone()
    if not paper_row or paper_row.status not in ("graded", "judged"):
        raise HTTPException(status_code=400, detail="该考试尚未完成阅卷，无法生成反馈")

    # 获取班级总人数
    class_rank_data = await feedback_query.get_class_rank_info(exam_id, class_name)
    total_students = len(class_rank_data)

    # 构建答题数据
    answer_data = []
    for ans in answers:
        answer_data.append({
            "question_id": ans.get("question_id"),
            "question_description": ans.get("question_description", ""),
            "question_type": ans.get("question_type", ""),
            "student_answer": ans.get("student_answer") or "",
            "correct_answer": ans.get("correct_answer", ""),
            "score": float(ans.get("score", 0) or 0),
            "max_point": float(ans.get("max_point", 0)),
            "options": ans.get("options"),
            "analysis": ans.get("analysis"),
        })

    # 生成 Markdown 反馈内容
    markdown_content = generate_feedback_markdown(
        student_name=student_name,
        student_sid=student_sid,
        class_name=class_name,
        exam_name=exam_row.exam_name,
        subject=exam_row.subject,
        total_score=float(exam_row.total_score or 0),
        total_points=float(exam_row.total_points or 100),
        rank_in_class=exam_row.rank_in_class,
        total_students=total_students,
        answers=answer_data,
        start_time=exam_row.start_time.isoformat() if exam_row.start_time else None,
        end_time=exam_row.end_time.isoformat() if exam_row.end_time else None,
    )

    # 生成 PDF
    try:
        pdf_path = generate_pdf(markdown_content, student_sid, exam_id)
    except Exception as e:
        logger.error(f"PDF 生成失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"PDF 生成失败: {str(e)}")

    # 记录到数据库
    try:
        await feedback_query.create_feedback(
            sid=student_sid,
            sname=student_name,
            exam_id=exam_id,
            exam_name=exam_row.exam_name,
            url=pdf_path,
        )
    except Exception as e:
        logger.error(f"保存反馈记录失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="保存反馈记录失败")

    return {
        "message": "个性化学习反馈已成功生成",
        "url": pdf_path,
        "already_exists": False
    }


@router.get("/{exam_id}/pdf")
async def download_feedback_pdf(
    exam_id: str,
    current_student: dict = Depends(_get_current_student),
    session: AsyncSession = Depends(get_session)
):
    """
    下载指定考试的个性化学习反馈 PDF

    如果反馈尚未生成，会自动触发生成。
    """
    student_sid = current_student["sid"]
    student_id = current_student["id"]
    feedback_query = FeedbackQuery(session)

    # 检查数据库中是否有记录
    feedback_record = await feedback_query.find_by_sid_and_exam(student_sid, exam_id)

    if not feedback_record:
        raise HTTPException(status_code=404, detail="该考试的个性化反馈尚未生成，请先点击生成反馈")

    pdf_path = feedback_record["url"]

    # 检查文件是否存在
    if not os.path.exists(pdf_path):
        raise HTTPException(status_code=404, detail="PDF 文件不存在，请重新生成反馈")

    # 获取考试名称用于文件名
    exam_name = feedback_record.get("exam_name", exam_id)

    return FileResponse(
        path=pdf_path,
        media_type="application/pdf",
        filename=f"学习反馈_{exam_name}.pdf"
    )
