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

class QuestionUpdate(BaseModel):
    description: str
    bank_id: int
    type: str
    answer: str
    options: Optional[list[str]] = None
    analysis: Optional[str] = None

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

    async def get_exams(self,exam_id: int) -> list[dict]:
        """获取 某一场考试的得分信息"""
        return await self.select(
            "exam_score_summary",
            QueryOptions(conditions=[QueryCondition(field="exam_id", value=exam_id)])
        )

class TeacherCreate(BaseQuery):
    def __init__(self,session: AsyncSession):
        super().__init__(session)

    """
    创建题库
    :param question_bank:
    :return:
    """
    async def create_question_bank(self,question_bank: QuestionBank):
        return await self.insert(
            "question_bank",
            {"author_id":question_bank.author_id,"name":question_bank.name,"description":question_bank.description},
            returning="*"
        )

    """
    删除题库
    :param bank_id:
    :return 
    """
    async def delete_question_bank(self,question_bank_id: int):
        from ..base import QueryCondition, QueryOptions
        return await self.delete(
            "question_bank",
            QueryOptions(conditions=[QueryCondition(field="id", value=question_bank_id)]),
            returning="*"
        )

    async def update_question_bank(self, bank_id: int, question_bank: QuestionBank):
        """
        更新题库
        :param bank_id: 题库ID
        :param question_bank: 题库数据
        :return:
        """
        from ..base import QueryCondition, QueryOptions

        return await self.update(
            "question_bank",
            {"name": question_bank.name, "description": question_bank.description},
            QueryOptions(conditions=[QueryCondition(field="id", value=bank_id)]),
            returning="*"
        )

    async def update_question(self, question_id: int, question: QuestionUpdate):
        """
        更新题目
        :param question_id:
        :return:
        """
        from ..base import QueryCondition, QueryOptions
        import json

        update_data = {
            "description": question.description,
            "answer": question.answer,
            "type": question.type,
            "bank_id": question.bank_id
        }
        if question.options:
            update_data["options"] = json.dumps(question.options, ensure_ascii=False)
        if question.analysis:
            update_data["analysis"] = question.analysis

        return await self.update(
            "question",
            update_data,
            QueryOptions(conditions=[QueryCondition(field="id", value=question_id)]),
            returning="*"
        )

    async def delete_question(self,question_id:int):
        """
        删除题目
        :param question_id: 题目ID
        :return: 删除的记录数
        """
        from ..base import QueryCondition, QueryOptions

        result = await self.delete(
            "question",
            QueryOptions(conditions=[QueryCondition(field="id", value=question_id)]),
            returning="id"
        )
        return result

    async def delete_exam(self, exam_id: int):
        """
        删除考试
        :param exam_id: 考试ID (exam.id)
        :return: 删除的考试信息
        """
        from ..base import QueryCondition, QueryOptions

        # 先删除关联的考试答题记录
        await self.execute(
            "DELETE FROM exam_record WHERE exam_id = (SELECT exam_id FROM exam WHERE id = :exam_id)",
            {"exam_id": exam_id},
            fetch="none"
        )

        # 先获取考试的exam_id（字符串格式）
        exam_id_result = await self.execute(
            "SELECT exam_id FROM exam WHERE id = :exam_id",
            {"exam_id": exam_id},
            fetch="one"
        )
        if not exam_id_result:
            raise ValueError(f"考试ID {exam_id}不存在")
        exam_str_id = exam_id_result['exam_id']

        # 删除关联的考试记录
        await self.execute(
            "DELETE FROM exam_record WHERE exam_id = :exam_str_id",
            {"exam_str_id": exam_str_id},
            fetch="none"
        )

        # 删除关联的学生答卷
        await self.execute(
            "DELETE FROM student_paper WHERE exam_id = :exam_id",
            {"exam_id": exam_id},
            fetch="none"
        )

        # 删除关联的成绩汇总
        await self.execute(
            "DELETE FROM exam_score_summary WHERE exam_id = :exam_str_id",
            {"exam_str_id": exam_str_id},
            fetch="none"
        )

        # 删除关联的试卷题目
        await self.execute(
            "DELETE FROM exam_paper WHERE exam_id = :exam_id",
            {"exam_id": exam_id},
            fetch="none"
        )

        # 删除关联的作弊记录
        await self.execute(
            "DELETE FROM cheating_record WHERE exam_id = :exam_str_id",
            {"exam_str_id": exam_str_id},
            fetch="none"
        )

        # 删除关联的申诉记录
        await self.execute(
            "DELETE FROM appeal_record WHERE exam_id = :exam_str_id",
            {"exam_str_id": exam_str_id},
            fetch="none"
        )

        # 删除考试
        result = await self.delete(
            "exam",
            QueryOptions(conditions=[QueryCondition(field="id", value=exam_id)]),
            returning="*"
        )

        await self._session.commit()
        return result