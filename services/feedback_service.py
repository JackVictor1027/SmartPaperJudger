"""
个性化学习反馈业务逻辑服务层

处理反馈记录查询、反馈生成、PDF下载等业务逻辑
"""
import os
import logging
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from database.dao import FeedbackQuery
from app.services.feedback_generator import generate_feedback_markdown
from app.services.pdf_generator import generate_pdf

logger = logging.getLogger(__name__)


class FeedbackService:
    """个性化学习反馈服务类"""

    def __init__(self, session: AsyncSession):
        self.session = session
        self.feedback_query = FeedbackQuery(session)

    async def get_feedback_records(self, student_id: int) -> list[dict]:
        """获取学生的反馈记录列表"""
        graded_exams = await self.feedback_query.get_student_graded_exams(student_id)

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
        return records

    async def generate_feedback(self, student_id: int, student_sid: str,
                                 student_name: str, class_name: str,
                                 exam_id: str) -> dict:
        """生成个性化学习反馈"""
        # 删除已有反馈
        existing = await self.feedback_query.find_by_sid_and_exam(student_sid, exam_id)
        if existing:
            old_path = existing["url"]
            if os.path.exists(old_path):
                os.remove(old_path)
            await self.feedback_query.delete_feedback(student_sid, exam_id)

        # 获取答题详情
        answers = await self.feedback_query.get_student_exam_answers(exam_id, student_id)
        if not answers:
            return {"error": "未找到该考试的答题记录"}

        # 获取考试信息和成绩
        exam_row = await self.feedback_query.get_exam_score_info(exam_id, student_id)
        if not exam_row:
            return {"error": "未找到考试信息或成绩记录"}

        # 检查答卷状态
        paper_status = await self.feedback_query.get_paper_status_by_exam_code(exam_id, student_id)
        if paper_status not in ("graded", "judged"):
            return {"error": "该考试尚未完成阅卷，无法生成反馈"}

        # 获取班级排名数据
        class_rank_data = await self.feedback_query.get_class_rank_info(exam_id, class_name)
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
            exam_name=exam_row["exam_name"],
            subject=exam_row["subject"],
            total_score=float(exam_row["total_score"] or 0),
            total_points=float(exam_row["total_points"] or 100),
            rank_in_class=exam_row["rank_in_class"],
            total_students=total_students,
            answers=answer_data,
            start_time=exam_row["start_time"].isoformat() if exam_row.get("start_time") else None,
            end_time=exam_row["end_time"].isoformat() if exam_row.get("end_time") else None,
        )

        # 生成 PDF
        try:
            pdf_path = generate_pdf(markdown_content, student_sid, exam_id)
        except Exception as e:
            logger.error(f"PDF 生成失败: {e}", exc_info=True)
            return {"error": f"PDF 生成失败: {str(e)}"}

        # 记录到数据库
        try:
            await self.feedback_query.create_feedback(
                sid=student_sid, sname=student_name,
                exam_id=exam_id, exam_name=exam_row["exam_name"],
                url=pdf_path,
            )
        except Exception as e:
            logger.error(f"保存反馈记录失败: {e}", exc_info=True)
            return {"error": "保存反馈记录失败"}

        return {
            "message": "个性化学习反馈已成功生成",
            "url": pdf_path,
            "already_exists": False
        }

    async def get_feedback_pdf(self, student_sid: str, exam_id: str) -> dict:
        """获取反馈PDF信息"""
        feedback_record = await self.feedback_query.find_by_sid_and_exam(student_sid, exam_id)
        if not feedback_record:
            return {"error": "该考试的个性化反馈尚未生成，请先点击生成反馈"}

        pdf_path = feedback_record["url"]
        if not os.path.exists(pdf_path):
            return {"error": "PDF 文件不存在，请重新生成反馈"}

        return {
            "pdf_path": pdf_path,
            "exam_name": feedback_record.get("exam_name", exam_id),
        }
