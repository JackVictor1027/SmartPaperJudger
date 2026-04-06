"""
作弊与申诉记录数据访问模块
"""
import string
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
import logging

from ..base import BaseQuery, QueryCondition, QueryOptions
from .student import StudentQuery

logger = logging.getLogger(__name__)


class CheatingQuery(BaseQuery):
    """作弊记录数据访问类"""

    def __init__(self, session: AsyncSession):
        super().__init__(session)

    async def get_cheating_records(
        self,
        exam_id: Optional[str] = None,
        student_id: Optional[str] = None,
        page: int = 1,
        page_size: int = 10,
    ) -> dict:
        """
        分页查询作弊记录（教师端），附带申诉信息

        Returns:
            {"items": [...], "total": int, "page": int, "page_size": int}
        """
        conditions = []
        params = {}

        if exam_id is not None:
            conditions.append("cr.exam_id = :exam_id")
            params["exam_id"] = exam_id

        if student_id is not None:
            conditions.append("cr.student_id::text = :student_id")
            params["student_id"] = str(student_id)

        where_clause = ""
        if conditions:
            where_clause = "WHERE " + " AND ".join(conditions)

        # 计算总数
        count_sql = f"SELECT COUNT(*) as total FROM cheating_record cr {where_clause}"
        count_result = await self.execute(count_sql, params, fetch="one")
        total = count_result["total"] if count_result else 0

        # 查询数据
        offset = (page - 1) * page_size
        data_sql = f"""
            SELECT
                cr.id,
                cr.exam_id,
                cr.student_id,
                cr.capture_time,
                cr.description,
                cr.punishment,
                cr.report_url,
                e.exam_name,
                s.name as student_name,
                s.sid as student_sid,
                ar.id as appeal_id,
                ar.appeal_status,
                ar.appeal_text
            FROM cheating_record cr
            LEFT JOIN exam e ON cr.exam_id = e.exam_id
            LEFT JOIN student s ON (
                s.id::text = cr.student_id::text
                OR s.sid::text = cr.student_id::text
            )
            LEFT JOIN appeal_record ar ON ar.exam_id = cr.exam_id
                AND ar.student_id = s.id
            {where_clause}
            ORDER BY cr.capture_time DESC
            LIMIT :limit OFFSET :offset
        """
        params["limit"] = page_size
        params["offset"] = offset
        rows = await self.execute(data_sql, params, fetch="all")

        # 转换数据格式，匹配前端 CheatingRecord 接口
        items = []
        for row in rows:
            items.append({
                "id": row["id"],
                "exam_id": row["exam_id"],
                "exam_title": row["exam_name"] or "",
                "student_id": row["student_id"],
                "student_name": row["student_name"] or "",
                "student_sid": row["student_sid"] or "",
                "type": self._extract_risk_level(row["description"]),
                "description": row["description"] or "",
                "evidence": row["report_url"] or "",
                "detected_at": str(row["capture_time"]) if row["capture_time"] else "",
                "punishment": row["punishment"] or "",
                "appealed": row["appeal_id"] is not None,
                "appeal_status": row["appeal_status"] if row["appeal_id"] else None,
                "appeal_text": row["appeal_text"] if row["appeal_id"] else None,
            })

        return {
            "items": items,
            "total": total,
            "page": page,
            "page_size": page_size,
        }

    async def get_student_cheating_records(self, student_id: str) -> list[dict]:
        """
        查询学生的作弊记录（学生端），附带申诉信息
        """
        sql = """
            SELECT
                cr.id,
                cr.exam_id,
                cr.student_id,
                cr.capture_time,
                cr.description,
                cr.punishment,
                cr.report_url,
                e.exam_name,
                s.name as student_name,
                s.sid as student_sid,
                ar.id as appeal_id,
                ar.appeal_status,
                ar.appeal_text
            FROM cheating_record cr
            LEFT JOIN exam e ON cr.exam_id = e.exam_id
            LEFT JOIN student s ON (
                s.id::text = cr.student_id::text
                OR s.sid::text = cr.student_id::text
            )
            LEFT JOIN appeal_record ar ON ar.exam_id = cr.exam_id
                AND ar.student_id = s.id
            WHERE cr.student_id::text = :student_id
            ORDER BY cr.capture_time DESC
        """
        rows = await self.execute(sql, {"student_id": str(student_id)}, fetch="all")  # 转换为字符串以匹配数据库 VARCHAR 类型

        items = []
        for row in rows:
            items.append({
                "id": row["id"],
                "exam_id": row["exam_id"],
                "exam_title": row["exam_name"] or "",
                "student_id": row["student_id"],
                "student_name": row["student_name"] or "",
                "student_sid": row["student_sid"] or "",
                "type": self._extract_risk_level(row["description"]),
                "description": row["description"] or "",
                "evidence": row["report_url"] or "",
                "detected_at": str(row["capture_time"]) if row["capture_time"] else "",
                "punishment": row["punishment"] or "",
                "appealed": row["appeal_id"] is not None,
                "appeal_status": row["appeal_status"] if row["appeal_id"] else None,
                "appeal_text": row["appeal_text"] if row["appeal_id"] else None,
            })
        return items

    async def insert_cheating_record(self, data: dict) -> dict:
        """
        插入一条作弊记录

        Args:
            data: {
                exam_id, student_id, capture_time, description, punishment, report_url
            }
        """
        return await self.insert(
            "cheating_record",
            data,
            returning="id, exam_id, student_id, capture_time, description, punishment, report_url",
        )

    async def delete_cheating_record(self, record_id: int) -> bool:
        """删除一条作弊记录"""
        await self.delete(
            "cheating_record",
            QueryOptions(conditions=[
                QueryCondition(field="id", value=record_id),
            ]),
        )
        return True

    async def submit_appeal(self, data: dict) -> dict:
        """
        提交申诉

        Args:
            data: { exam_id, student_id, appeal_text, proof_img }
        """
        return await self.insert(
            "appeal_record",
            data,
            returning="id, exam_id, student_id, appeal_time, appeal_status, appeal_text",
        )

    async def handle_appeal(
        self,
        exam_id: str,
        student_id: str | int,
        approved: bool,
        reason: str,
    ) -> bool:
        """
        教师处理申诉

        Args:
            exam_id: 考试ID
            student_id: cheating_record 中的 student_id（多为学号 sid 字符串；旧数据可能为数字字符串）
            approved: 是否通过
            reason: 处理理由
        """
        cheating_key = str(student_id)
        sq = StudentQuery(self._session)
        st_row = await sq.find_by_sid(cheating_key)
        if not st_row and cheating_key.isdigit():
            st_row = await sq.find_by_id(int(cheating_key))
        appeal_student_pk = st_row["id"] if st_row else None

        if appeal_student_pk is None:
            logger.error(
                "处理申诉失败：无法将 cheating_record.student_id=%r 映射到学生主键",
                cheating_key,
            )
            return False

        status = "approved" if approved else "rejected"
        await self.update(
            "appeal_record",
            {"appeal_status": status},
            QueryOptions(conditions=[
                QueryCondition(field="exam_id", value=exam_id),
                QueryCondition(field="student_id", value=appeal_student_pk),
            ]),
        )

        # 删除作弊记录时按表中实际存储的键（sid 或旧数据中的 id 文本）
        if approved:
            await self.delete(
                "cheating_record",
                QueryOptions(conditions=[
                    QueryCondition(field="exam_id", value=exam_id),
                    QueryCondition(field="student_id", value=cheating_key),
                ]),
            )

        return True

    async def get_appeal_by_student_exam(
        self, exam_id: str, student_id: str
    ) -> Optional[dict]:
        """查询学生在某场考试中是否已提交申诉"""
        return await self.select_one(
            "appeal_record",
            QueryOptions(conditions=[
                QueryCondition(field="exam_id", value=exam_id),
                QueryCondition(field="student_id", value=student_id),
            ]),
        )

    @staticmethod
    def _extract_risk_level(description: str) -> str:
        """从描述文本中提取风险等级"""
        if not description:
            return "low"
        if "高风险" in description or "高度相似" in description or "极大概" in description:
            return "high"
        if "中风险" in description or "较高" in description:
            return "medium"
        return "low"
