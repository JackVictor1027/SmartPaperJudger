"""
教师相关查询模块
"""
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from sqlalchemy import text
import logging

from ..base import BaseQuery, QueryCondition, QueryOptions

logger = logging.getLogger(__name__)

class QuestionBank(BaseModel):
    author_id: int
    name: str
    description: str

class TeacherQuery(BaseQuery):
    """教师数据访问类"""

    def __init__(self, session: AsyncSession):
        super().__init__(session)

    async def find_by_id(self, teacher_id: int) -> Optional[dict]:
        """根据 ID 查询教师"""
        return await self.select_one(
            "teacher",
            QueryOptions(conditions=[
                QueryCondition(field="id", value=teacher_id)
            ])
        )

    async def find_by_name(self, name: str) -> Optional[dict]:
        """根据姓名查询教师"""
        return await self.select_one(
            "teacher",
            QueryOptions(conditions=[
                QueryCondition(field="name", value=name)
            ])
        )

    async def verify_password(self, teacher_id: int, password: str) -> bool:
        """
        验证教师密码

        TODO: 实际应用中应使用密码哈希比对（如 bcrypt）
        """
        teacher = await self.find_by_id(teacher_id)
        if not teacher:
            return False
        return teacher["password"] == password

    async def create(self, name: str, password: str) -> dict:
        """
        创建教师

        TODO: 实际应用中应对密码进行哈希处理
        """
        return await self.insert(
            "teacher",
            {"name": name, "password": password},
            returning="*"
        )

    async def get_exams(self, teacher_id: int, *, status: Optional[str] = None) -> list[dict]:
        """获取教师创建的所有考试"""
        conditions = [QueryCondition(field="creator_id", value=teacher_id)]

        if status:
            conditions.append(QueryCondition(field="status", value=status))

        return await self.select(
            "exam",
            QueryOptions(
                conditions=conditions,
                order_by="start_time DESC"
            )
        )

    async def get_question_banks(self, teacher_id: int) -> list[dict]:
        """获取教师创建的题库"""
        return await self.select(
            "question_bank",
            QueryOptions(
                conditions=[QueryCondition(field="author_id", value=teacher_id)],
                order_by="update_time DESC"
            )
        )

    async def get_stats(self, teacher_id: int) -> dict:
        """获取教师统计数据"""
        # 考试数量
        exam_count = await self.count(
            "exam",
            QueryOptions(conditions=[QueryCondition(field="creator_id", value=teacher_id)])
        )

        # 题库数量
        bank_count = await self.count(
            "question_bank",
            QueryOptions(conditions=[QueryCondition(field="author_id", value=teacher_id)])
        )

        # 题目数量（通过题库关联）
        sql = """
            SELECT COUNT(*) as count
            FROM question q
            JOIN question_bank qb ON q.bank_id = qb.id
            WHERE qb.author_id = :teacher_id
        """
        result = await self.execute(sql, {"teacher_id": teacher_id}, fetch="one")
        question_count = result["count"] if result else 0

        return {
            "exam_count": exam_count,
            "bank_count": bank_count,
            "question_count": question_count,
        }

class TeacherCreate(BaseQuery):
    def __init__(self,session: AsyncSession):
        super().__init__(session)

    async def create_question_bank(self,question_bank: QuestionBank):
        """
        创建题库
        :param question_bank:
        :return:
        """
        return await self.insert(
            "question_bank",
            {"author_id":question_bank.author_id,"name":question_bank.name,"description":question_bank.description},
            returning="*"
        )