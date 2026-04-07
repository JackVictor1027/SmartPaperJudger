"""
学生相关查询模块
"""
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
import logging

from ..base import BaseQuery, QueryCondition, QueryOptions

logger = logging.getLogger(__name__)


class StudentQuery(BaseQuery):
    """学生数据访问类"""

    def __init__(self, session: AsyncSession):
        super().__init__(session)

    async def find_by_id(self, student_id: int) -> Optional[dict]:
        """根据 ID 查询学生"""
        return await self.select_one(
            "student",
            QueryOptions(conditions=[
                QueryCondition(field="id", value=student_id)
            ])
        )

    async def find_by_sid(self, sid: str) -> Optional[dict]:
        """根据学号查询学生"""
        return await self.select_one(
            "student",
            QueryOptions(conditions=[
                QueryCondition(field="sid", value=sid)
            ])
        )

    async def find_by_name(self, name: str) -> Optional[dict]:
        """根据姓名查询学生"""
        return await self.select_one(
            "student",
            QueryOptions(conditions=[
                QueryCondition(field="name", value=name)
            ])
        )

    async def get_sid_map_by_ids(self, student_ids: list[int]) -> dict[int, str]:
        """将学生主键 id 批量映射为学号 sid（cheating_record.student_id 等 VARCHAR 字段用）。"""
        if not student_ids:
            return {}
        unique = list(dict.fromkeys(student_ids))
        sql = "SELECT id, sid FROM student WHERE id = ANY(:ids)"
        rows = await self.execute(sql, {"ids": unique}, fetch="all")
        return {int(row["id"]): str(row["sid"]) for row in rows}

    async def verify_password(self, student_id: int, password: str) -> bool:
        """
        验证学生密码

        TODO: 实际应用中应使用密码哈希比对（如 bcrypt）
        """
        student = await self.find_by_id(student_id)
        if not student:
            return False
        return student["password"] == password

    async def get_by_class(self, class_id: int) -> list[dict]:
        """获取班级所有学生"""
        return await self.select(
            "student",
            QueryOptions(
                conditions=[QueryCondition(field="class_id", value=class_id)],
                order_by="sid ASC"
            )
        )

    async def get_with_class(self, student_id: int) -> Optional[dict]:
        """获取学生信息（含班级名称）"""
        sql = """
            SELECT s.*, c.class_name
            FROM student s
            JOIN class c ON s.class_id = c.id
            WHERE s.id = :student_id
        """
        return await self.execute(sql, {"student_id": student_id}, fetch="one")

    async def get_class_name(self, student_id: int) -> Optional[str]:
        """获取学生所在班级名称"""
        sql = """
            SELECT c.class_name
            FROM student s
            JOIN class c ON s.class_id = c.id
            WHERE s.id = :student_id
        """
        result = await self.execute(sql, {"student_id": student_id}, fetch="one")
        return result["class_name"] if result else None

    async def get_exam_scores(self, student_id: int) -> list[dict]:
        """获取学生所有考试成绩"""
        sql = """
            SELECT ess.*, e.exam_name, e.subject, e.start_time, e.limit_time
            FROM exam_score_summary ess
            JOIN exam e ON ess.exam_id = e.exam_id
            WHERE ess.student_id = :student_id
            ORDER BY e.start_time DESC
        """
        return await self.execute(sql, {"student_id": student_id}, fetch="all")

    async def get_exam_score(self, exam_id: str, student_id: int) -> Optional[dict]:
        """获取学生在指定考试中的成绩"""
        return await self.select_one(
            "exam_score_summary",
            QueryOptions(conditions=[
                QueryCondition(field="exam_id", value=exam_id),
                QueryCondition(field="student_id", value=student_id),
            ])
        )

    async def get_exam_records(
        self,
        exam_id: str,
        student_id: int,
    ) -> list[dict]:
        """获取学生在考试中的答题记录"""
        sql = """
            SELECT er.*, q.description, q.type, q.point, q.answer as correct_answer
            FROM exam_record er
            JOIN question q ON er.question_id = q.id
            WHERE er.exam_id = :exam_id AND er.student_id = :student_id
            ORDER BY er.question_id
        """
        return await self.execute(
            sql,
            {"exam_id": exam_id, "student_id": student_id},
            fetch="all"
        )

    async def get_cheating_records(self, student_id: int) -> list[dict]:
        """获取学生作弊记录"""
        return await self.select(
            "cheating_record",
            QueryOptions(
                conditions=[QueryCondition(field="student_id", value=student_id)],
                order_by="capture_time DESC"
            )
        )

    async def get_appeal_records(self, student_id: int) -> list[dict]:
        """获取学生申诉记录"""
        return await self.select(
            "appeal_record",
            QueryOptions(
                conditions=[QueryCondition(field="student_id", value=student_id)],
                order_by="appeal_time DESC"
            )
        )

    async def has_submitted_exam(self, exam_id: str, student_id: int) -> bool:
        """检查学生是否已提交指定考试"""
        sql = """
            SELECT 1
            FROM exam_score_summary
            WHERE exam_id = :exam_id AND student_id = :student_id
        """
        result = await self.execute(sql, {"exam_id": exam_id, "student_id": student_id}, fetch="one")
        return result is not None