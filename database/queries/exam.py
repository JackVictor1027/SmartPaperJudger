"""
考试相关查询模块
"""
from typing import Optional
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
import logging

from ..base import BaseQuery, QueryCondition, QueryOptions

logger = logging.getLogger(__name__)


class ExamQuery(BaseQuery):
    """考试数据访问类"""

    def __init__(self, session: AsyncSession):
        super().__init__(session)

    async def find_by_id(self, exam_id: str) -> Optional[dict]:
        """根据考试 ID 查询"""
        return await self.select_one(
            "exam",
            QueryOptions(conditions=[
                QueryCondition(field="exam_id", value=exam_id)
            ])
        )

    async def get_questions(self, exam_id: str) -> list[dict]:
        """获取考试的所有题目"""
        sql = """
            SELECT q.*
            FROM question q
            JOIN exam_paper ep ON q.id = ep.question_id
            WHERE ep.exam_id = :exam_id
            ORDER BY q.id
        """
        return await self.execute(sql, {"exam_id": exam_id}, fetch="all")

    async def get_exam_with_questions(self, exam_id: str) -> Optional[dict]:
        """获取考试详情（含题目）"""
        exam = await self.find_by_id(exam_id)
        if not exam:
            return None

        questions = await self.get_questions(exam_id)
        exam["questions"] = questions
        return exam

    async def get_exams_by_status(
        self,
        status: str,
        *,
        subject: Optional[str] = None,
    ) -> list[dict]:
        """根据状态获取考试列表"""
        conditions = [QueryCondition(field="status", value=status)]

        if subject:
            conditions.append(QueryCondition(field="subject", value=subject))

        return await self.select(
            "exam",
            QueryOptions(
                conditions=conditions,
                order_by="start_time DESC"
            )
        )

    async def get_participants(self, exam_id: str) -> list[dict]:
        """获取考试参与学生"""
        sql = """
            SELECT DISTINCT s.id, s.sid, s.name, c.class_name
            FROM exam_score_summary ess
            JOIN student s ON ess.student_id = s.id
            JOIN class c ON s.class_id = c.id
            WHERE ess.exam_id = :exam_id
            ORDER BY c.class_name, s.sid
        """
        return await self.execute(sql, {"exam_id": exam_id}, fetch="all")

    async def get_score_summary(self, exam_id: str) -> dict:
        """获取考试成绩统计摘要"""
        sql = """
            SELECT
                COUNT(*) as total_count,
                AVG(total_score) as avg_score,
                MAX(total_score) as max_score,
                MIN(total_score) as min_score,
                STDDEV(total_score) as stddev_score
            FROM exam_score_summary
            WHERE exam_id = :exam_id
        """
        result = await self.execute(sql, {"exam_id": exam_id}, fetch="one")
        return result or {}

    async def get_score_distribution(self, exam_id: str) -> list[dict]:
        """获取成绩分布"""
        sql = """
            SELECT
                CASE
                    WHEN total_score >= 90 THEN '优秀'
                    WHEN total_score >= 80 THEN '良好'
                    WHEN total_score >= 70 THEN '中等'
                    WHEN total_score >= 60 THEN '及格'
                    ELSE '不及格'
                END as grade,
                COUNT(*) as count
            FROM exam_score_summary
            WHERE exam_id = :exam_id
            GROUP BY grade
            ORDER BY
                CASE grade
                    WHEN '优秀' THEN 1
                    WHEN '良好' THEN 2
                    WHEN '中等' THEN 3
                    WHEN '及格' THEN 4
                    ELSE 5
                END
        """
        return await self.execute(sql, {"exam_id": exam_id}, fetch="all")

    async def get_question_scores(self, exam_id: str) -> list[dict]:
        """获取题目得分统计"""
        sql = """
            SELECT
                er.question_id,
                q.description,
                q.type,
                q.point as max_point,
                AVG(er.score) as avg_score,
                COUNT(*) as answer_count
            FROM exam_record er
            JOIN question q ON er.question_id = q.id
            WHERE er.exam_id = :exam_id
            GROUP BY er.question_id, q.description, q.type, q.point
            ORDER BY er.question_id
        """
        return await self.execute(sql, {"exam_id": exam_id}, fetch="all")

    async def update_status(self, exam_id: str, status: str) -> bool:
        """更新考试状态"""
        await self.update(
            "exam",
            {"status": status},
            QueryOptions(conditions=[
                QueryCondition(field="exam_id", value=exam_id)
            ])
        )
        return True

    async def add_question(self, exam_id: str, question_id: int) -> None:
        """向考试添加题目"""
        await self.insert(
            "exam_paper",
            {"exam_id": exam_id, "question_id": question_id}
        )

    async def remove_question(self, exam_id: str, question_id: int) -> None:
        """从考试中移除题目"""
        await self.delete(
            "exam_paper",
            QueryOptions(conditions=[
                QueryCondition(field="exam_id", value=exam_id),
                QueryCondition(field="question_id", value=question_id),
            ])
        )

    async def submit_answer(
        self,
        exam_id: str,
        student_id: int,
        question_id: int,
        answer: str,
        score: float,
    ) -> dict:
        """提交答案"""
        return await self.insert(
            "exam_record",
            {
                "exam_id": exam_id,
                "student_id": student_id,
                "question_id": question_id,
                "answer": answer,
                "score": score,
            },
            returning="*"
        )

    async def update_score_summary(
        self,
        exam_id: str,
        student_id: int,
        total_score: float,
        rank: int,
        feedback_url: Optional[str] = None,
        exam_name: Optional[str] = None,
    ) -> None:
        """更新学生成绩汇总"""
        await self.execute(
            """
            INSERT INTO exam_score_summary (exam_id, student_id, total_score, rank_in_class, feedback_url, exam_name)
            VALUES (:exam_id, :student_id, :total_score, :rank, :feedback_url, :exam_name)
            ON CONFLICT (exam_id, student_id)
            DO UPDATE SET
                total_score = EXCLUDED.total_score,
                rank_in_class = EXCLUDED.rank_in_class,
                feedback_url = COALESCE(EXCLUDED.feedback_url, exam_score_summary.feedback_url),
                exam_name = COALESCE(EXCLUDED.exam_name, exam_score_summary.exam_name)
            """,
            {
                "exam_id": exam_id,
                "student_id": student_id,
                "total_score": total_score,
                "rank": rank,
                "feedback_url": feedback_url,
                "exam_name": exam_name,
            },
            fetch="none"
        )
        await self._session.commit()

