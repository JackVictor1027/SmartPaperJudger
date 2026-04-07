"""
个性化学习反馈数据库查询模块
"""

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from database.base import BaseQuery
import logging

logger = logging.getLogger(__name__)


class FeedbackQuery(BaseQuery):
    """个性化学习反馈查询类"""

    def __init__(self, session: AsyncSession):
        super().__init__(session)

    async def find_by_sid_and_exam(self, sid: str, exam_id: str) -> dict | None:
        """根据学号和考试ID查找反馈记录"""
        sql = """
            SELECT id, sid, sname, exam_id, exam_name, url, create_time
            FROM feedback
            WHERE sid = :sid AND exam_id = :exam_id
        """
        return await self.execute(sql, {"sid": sid, "exam_id": exam_id}, fetch="one")

    async def find_by_student_sid(self, sid: str) -> list[dict]:
        """获取某位学生的所有反馈记录"""
        sql = """
            SELECT f.id, f.sid, f.sname, f.exam_id, f.exam_name, f.url, f.create_time
            FROM feedback f
            WHERE f.sid = :sid
            ORDER BY f.create_time DESC
        """
        return await self.execute(sql, {"sid": sid}, fetch="all")

    async def create_feedback(self, sid: str, sname: str, exam_id: str,
                               exam_name: str, url: str) -> dict | None:
        """创建反馈记录"""
        sql = """
            INSERT INTO feedback (sid, sname, exam_id, exam_name, url, create_time)
            VALUES (:sid, :sname, :exam_id, :exam_name, :url, NOW())
            RETURNING id, sid, sname, exam_id, exam_name, url, create_time
        """
        result = await self.execute(sql, {
            "sid": sid, "sname": sname, "exam_id": exam_id,
            "exam_name": exam_name, "url": url
        }, fetch="one")
        await self._session.commit()
        return result

    async def update_feedback_url(self, sid: str, exam_id: str, url: str) -> None:
        """更新反馈PDF路径"""
        sql = """
            UPDATE feedback SET url = :url
            WHERE sid = :sid AND exam_id = :exam_id
        """
        await self.execute(sql, {"sid": sid, "exam_id": exam_id, "url": url}, fetch="none")
        await self._session.commit()

    async def delete_feedback(self, sid: str, exam_id: str) -> None:
        """删除反馈记录"""
        sql = """
            DELETE FROM feedback
            WHERE sid = :sid AND exam_id = :exam_id
        """
        await self.execute(sql, {"sid": sid, "exam_id": exam_id}, fetch="none")
        await self._session.commit()

    async def get_student_graded_exams(self, student_id: int) -> list[dict]:
        """
        获取某位学生所有已阅卷完成（graded）的考试列表，
        同时标注是否已生成个性化反馈
        """
        sql = """
            SELECT
                e.id as exam_table_id,
                e.exam_id,
                e.exam_name,
                e.subject,
                e.start_time,
                e.end_time,
                e.total_points,
                ess.total_score,
                ess.rank_in_class,
                sp.status as paper_status,
                f.id as feedback_id,
                f.url as feedback_url,
                CASE WHEN f.id IS NOT NULL THEN true ELSE false END as has_feedback
            FROM student_paper sp
            JOIN exam e ON sp.exam_id = e.id
            LEFT JOIN exam_score_summary ess ON ess.exam_id = e.exam_id AND ess.student_id = sp.student_id
            LEFT JOIN student s ON sp.student_id = s.id
            LEFT JOIN feedback f ON f.sid = s.sid AND f.exam_id = e.exam_id
            WHERE sp.student_id = :student_id
              AND sp.status IN ('graded', 'judged')
            ORDER BY e.start_time DESC
        """
        return await self.execute(sql, {"student_id": student_id}, fetch="all")

    async def get_student_exam_answers(self, exam_id: str, student_id: int) -> list[dict]:
        """获取学生在某场考试中的所有答题详情"""
        sql = """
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
            JOIN exam e ON e.exam_id = er.exam_id
            JOIN exam_paper ep ON ep.exam_id = e.id AND ep.question_id = q.id
            WHERE er.exam_id = :exam_id AND er.student_id = :student_id
            ORDER BY q.id
        """
        return await self.execute(sql, {
            "exam_id": exam_id, "student_id": student_id
        }, fetch="all")

    async def get_student_info(self, student_id: int) -> dict | None:
        """获取学生信息（含班级）"""
        sql = """
            SELECT s.id, s.sid, s.name, c.class_name
            FROM student s
            JOIN class c ON s.class_id = c.id
            WHERE s.id = :student_id
        """
        return await self.execute(sql, {"student_id": student_id}, fetch="one")

    async def get_exam_score_info(self, exam_id: str, student_id: int) -> dict | None:
        """获取学生在考试中的成绩和排名信息"""
        sql = """
            SELECT e.exam_id, e.exam_name, e.subject, e.start_time, e.end_time, e.total_points,
                   ess.total_score, ess.rank_in_class
            FROM exam e
            JOIN exam_score_summary ess ON ess.exam_id = e.exam_id AND ess.student_id = :student_id
            WHERE e.exam_id = :exam_id
        """
        return await self.execute(sql, {"student_id": student_id, "exam_id": exam_id}, fetch="one")

    async def get_paper_status_by_exam_code(self, exam_id: str, student_id: int) -> str | None:
        """根据 exam_id 字符串获取学生答卷状态"""
        sql = """
            SELECT sp.status
            FROM student_paper sp
            JOIN exam e ON sp.exam_id = e.id
            WHERE e.exam_id = :exam_id AND sp.student_id = :student_id
        """
        result = await self.execute(sql, {"exam_id": exam_id, "student_id": student_id}, fetch="one")
        return result["status"] if result else None

    async def get_class_rank_info(self, exam_id: str, class_name: str) -> list[dict]:
        """获取某场考试某班级所有学生的排名信息"""
        sql = """
            SELECT
                s.sid, s.name,
                ess.total_score, ess.rank_in_class
            FROM exam_score_summary ess
            JOIN student s ON ess.student_id = s.id
            JOIN class c ON s.class_id = c.id
            WHERE ess.exam_id = :exam_id AND c.class_name = :class_name
            ORDER BY ess.rank_in_class
        """
        return await self.execute(sql, {
            "exam_id": exam_id, "class_name": class_name
        }, fetch="all")
