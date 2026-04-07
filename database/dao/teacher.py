"""
教师相关数据访问模块

负责教师、题库、题目的数据库操作
"""
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
import logging
import json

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
        """验证教师密码"""
        teacher = await self.find_by_id(teacher_id)
        if not teacher:
            return False
        return teacher["password"] == password

    async def create(self, name: str, password: str) -> dict:
        """创建教师"""
        return await self.insert(
            "teacher",
            {"name": name, "password": password},
            returning="*"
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

    async def get_question_banks_paginated(self, page: int = 1, page_size: int = 10) -> dict:
        """
        获取题库分页列表（含教师姓名和题目数量）

        Returns:
            {"items": [...], "total": int, "page": int, "page_size": int}
        """
        offset = (page - 1) * page_size

        list_sql = """
            SELECT qb.id, qb.name, qb.description, qb.author_id,
                   t.name as author, qb.update_time as updated_at,
                   (SELECT COUNT(*) FROM question q WHERE q.bank_id = qb.id) as question_count
            FROM question_bank qb
            LEFT JOIN teacher t ON qb.author_id = t.id
            ORDER BY qb.update_time DESC
            LIMIT :limit OFFSET :offset
        """
        items = await self.execute(list_sql, {"limit": page_size, "offset": offset}, fetch="all")

        total = await self.count("question_bank")

        return {"items": items, "total": total, "page": page, "page_size": page_size}

    async def check_question_bank_exists(self, name: str, author_id: int) -> bool:
        """检查同名题库是否已存在"""
        return await self.exists(
            "question_bank",
            QueryOptions(conditions=[
                QueryCondition(field="name", value=name),
                QueryCondition(field="author_id", value=author_id),
            ])
        )

    async def get_questions_by_bank(self, bank_id: int) -> list[dict]:
        """获取题库中的所有题目"""
        rows = await self.select(
            "question",
            QueryOptions(
                conditions=[QueryCondition(field="bank_id", value=bank_id)],
                order_by="id ASC"
            )
        )
        for row in rows:
            if row.get("options"):
                try:
                    row["options"] = json.loads(row["options"])
                except (json.JSONDecodeError, TypeError):
                    row["options"] = []
            else:
                row["options"] = []
        return rows

    async def get_stats(self, teacher_id: int) -> dict:
        """获取教师统计数据"""
        exam_count = await self.count(
            "exam",
            QueryOptions(conditions=[QueryCondition(field="creator_id", value=teacher_id)])
        )
        bank_count = await self.count(
            "question_bank",
            QueryOptions(conditions=[QueryCondition(field="author_id", value=teacher_id)])
        )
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

    async def get_exam_scores(self, exam_id) -> list[dict]:
        """获取某一场考试的得分信息"""
        return await self.select(
            "exam_score_summary",
            QueryOptions(conditions=[QueryCondition(field="exam_id", value=exam_id)])
        )

class TeacherCreate(BaseQuery):
    """教师写操作数据访问类（题库、题目、考试的创建/更新/删除）"""

    def __init__(self, session: AsyncSession):
        super().__init__(session)

    # ==================== 题库操作 ====================

    async def create_question_bank(self, question_bank: QuestionBank) -> dict:
        """创建题库"""
        return await self.insert(
            "question_bank",
            {"author_id": question_bank.author_id, "name": question_bank.name,
             "description": question_bank.description},
            returning="*"
        )

    async def delete_question_bank(self, question_bank_id: int):
        """删除题库"""
        return await self.delete(
            "question_bank",
            QueryOptions(conditions=[QueryCondition(field="id", value=question_bank_id)]),
            returning="*"
        )

    async def update_question_bank(self, bank_id: int, question_bank: QuestionBank):
        """更新题库"""
        return await self.update(
            "question_bank",
            {"name": question_bank.name, "description": question_bank.description},
            QueryOptions(conditions=[QueryCondition(field="id", value=bank_id)]),
            returning="*"
        )

    # ==================== 题目操作 ====================

    async def create_question(self, data: dict) -> dict:
        """
        创建题目

        Args:
            data: 包含 pid, description, answer, type, options(json), analysis, bank_id

        Returns:
            创建的题目记录
        """
        return await self.insert("question", data, returning="*")

    async def update_question(self, question_id: int, question: QuestionUpdate):
        """更新题目"""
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

    async def delete_question(self, question_id: int):
        """删除题目"""
        return await self.delete(
            "question",
            QueryOptions(conditions=[QueryCondition(field="id", value=question_id)]),
            returning="id"
        )

    # ==================== 考试操作 ====================

    async def create_exam(self, data: dict) -> dict:
        """
        创建考试

        Args:
            data: 考试字段字典

        Returns:
            创建的考试记录
        """
        return await self.insert("exam", data, returning="*")

    async def update_exam(self, exam_id: int, data: dict) -> dict:
        """
        更新考试基本信息

        Args:
            exam_id: exam.id (INT)
            data: 更新字段字典

        Returns:
            更新后的考试记录
        """
        return await self.update(
            "exam",
            data,
            QueryOptions(conditions=[QueryCondition(field="id", value=exam_id)]),
            returning="*"
        )

    async def delete_exam(self, exam_id: int):
        """删除考试（级联删除关联数据）"""
        # 先获取考试的exam_id（字符串格式）
        exam_id_result = await self.execute(
            "SELECT exam_id FROM exam WHERE id = :exam_id",
            {"exam_id": exam_id},
            fetch="one"
        )
        if not exam_id_result:
            raise ValueError(f"考试ID {exam_id}不存在")
        exam_str_id = exam_id_result['exam_id']

        # 删除关联数据
        await self.execute(
            "DELETE FROM exam_record WHERE exam_id = :exam_str_id",
            {"exam_str_id": exam_str_id}, fetch="none"
        )
        await self.execute(
            "DELETE FROM student_paper WHERE exam_id = :exam_id",
            {"exam_id": exam_id}, fetch="none"
        )
        await self.execute(
            "DELETE FROM exam_score_summary WHERE exam_id = :exam_str_id",
            {"exam_str_id": exam_str_id}, fetch="none"
        )
        await self.execute(
            "DELETE FROM exam_paper WHERE exam_id = :exam_id",
            {"exam_id": exam_id}, fetch="none"
        )
        await self.execute(
            "DELETE FROM cheating_record WHERE exam_id = :exam_str_id",
            {"exam_str_id": exam_str_id}, fetch="none"
        )
        await self.execute(
            "DELETE FROM appeal_record WHERE exam_id = :exam_str_id",
            {"exam_str_id": exam_str_id}, fetch="none"
        )

        # 删除考试
        result = await self.delete(
            "exam",
            QueryOptions(conditions=[QueryCondition(field="id", value=exam_id)]),
            returning="*"
        )
        await self._session.commit()
        return result