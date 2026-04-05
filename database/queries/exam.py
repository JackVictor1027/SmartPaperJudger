"""
考试相关查询模块
"""
from typing import Optional
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
import logging
import json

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

    # ==================== student_paper 相关查询 ====================

    async def create_student_papers(self, exam_id: int, class_name: str) -> None:
        """为班级中所有学生创建答卷记录，并为每位考生生成乱序的题目排列"""
        import random

        # 先检查是否已存在记录，避免重复插入
        check_sql = """
            SELECT COUNT(*) as count
            FROM student_paper
            WHERE exam_id = :exam_id
        """
        result = await self.execute(check_sql, {"exam_id": exam_id}, fetch="one")
        existing_count = result["count"] if result else 0

        if existing_count > 0:
            # 已存在记录，跳过创建
            logger.info(f"考试ID {exam_id} 已存在 {existing_count} 条学生答卷记录，跳过创建")
            return

        # 获取该考试的所有题目ID
        questions_sql = """
            SELECT question_id FROM exam_paper WHERE exam_id = :exam_id
        """
        question_rows = await self.execute(questions_sql, {"exam_id": exam_id}, fetch="all")
        question_ids = [row["question_id"] for row in question_rows]

        # 获取班级中所有学生
        students = await self.get_students_by_class_name(class_name)

        # 为每位学生生成不同的乱序题目排列
        for student in students:
            shuffled = question_ids.copy()
            random.shuffle(shuffled)
            question_order_json = json.dumps(shuffled)

            insert_sql = """
                INSERT INTO student_paper (exam_id, student_id, status, question_order)
                VALUES (:exam_id, :student_id, 'answering', :question_order)
            """
            await self.execute(
                insert_sql,
                {
                    "exam_id": exam_id,
                    "student_id": student["id"],
                    "question_order": question_order_json,
                },
                fetch="none",
            )

        await self._session.commit()
        logger.info(
            f"考试ID {exam_id} 已为班级 {class_name} 的 {len(students)} 名学生"
            f"创建答卷记录，每位考生题目顺序已打乱"
        )

    async def get_student_paper_status(self, exam_id: int, student_id: int) -> Optional[str]:
        """获取学生答卷状态"""
        sql = """
            SELECT status
            FROM student_paper
            WHERE exam_id = :exam_id AND student_id = :student_id
        """
        result = await self.execute(sql, {"exam_id": exam_id, "student_id": student_id}, fetch="one")
        return result["status"] if result else None

    async def update_student_paper_status(self, exam_id: int, student_id: int, status: str) -> None:
        """更新学生答卷状态"""
        sql = """
            UPDATE student_paper
            SET status = :status
            WHERE exam_id = :exam_id AND student_id = :student_id
        """
        await self.execute(sql, {"exam_id": exam_id, "student_id": student_id, "status": status}, fetch="none")
        await self._session.commit()

    async def get_student_papers_for_grading(
        self,
        exam_id: int,
        *,
        status: Optional[str] = None,
    ) -> list[dict]:
        """获取待阅卷的学生答卷列表"""
        conditions = ["sp.exam_id = :exam_id"]
        params = {"exam_id": exam_id}

        if status:
            conditions.append("sp.status = :status")
            params["status"] = status

        where_clause = " AND ".join(conditions)

        sql = f"""
            SELECT
                sp.id as paper_id,
                sp.exam_id,
                sp.student_id,
                sp.status,
                s.sid,
                s.name as student_name,
                c.class_name
            FROM student_paper sp
            JOIN student s ON sp.student_id = s.id
            JOIN class c ON s.class_id = c.id
            WHERE {where_clause}
            ORDER BY s.sid ASC
        """
        return await self.execute(sql, params, fetch="all")

    async def get_student_paper_detail(self, exam_id: int, student_id: int) -> Optional[dict]:
        """获取学生答卷详情（含题目和答案）"""
        sql = """
            SELECT
                sp.id as paper_id,
                sp.exam_id,
                sp.student_id,
                sp.status,
                s.sid,
                s.name as student_name,
                c.class_name,
                e.exam_name,
                e.subject,
                e.total_points,
                e.exam_id as exam_id_str  -- 获取字符串类型的考试ID
            FROM student_paper sp
            JOIN student s ON sp.student_id = s.id
            JOIN class c ON s.class_id = c.id
            JOIN exam e ON sp.exam_id = e.id
            WHERE sp.exam_id = :exam_id AND sp.student_id = :student_id
        """
        paper_info = await self.execute(sql, {"exam_id": exam_id, "student_id": student_id}, fetch="one")

        if not paper_info:
            return None

        # 获取答题记录（使用字符串类型的exam_id）
        answers_sql = """
            SELECT
                er.id as record_id,
                er.question_id,
                er.answer as student_answer,
                er.score,
                er.submitted_at,
                q.description as question_description,
                q.type as question_type,
                q.options as question_options,
                q.analysis as question_analysis,
                ep.point as max_point,
                q.answer as correct_answer
            FROM exam_record er
            JOIN question q ON er.question_id = q.id
            JOIN exam_paper ep ON ep.exam_id = :exam_db_id AND ep.question_id = q.id
            WHERE er.exam_id = :exam_id AND er.student_id = :student_id
            ORDER BY er.question_id
        """
        raw_answers = await self.execute(
            answers_sql,
            {"exam_id": paper_info["exam_id_str"], "student_id": student_id, "exam_db_id": exam_id},
            fetch="all"
        )

        # 处理答案数据，解析JSON字段
        processed_answers = []
        for ans in raw_answers:
            answer_dict = dict(ans)
            # 解析options字段（如果是选择题）
            if ans["question_options"]:
                try:
                    answer_dict["question_options"] = json.loads(ans["question_options"])
                except json.JSONDecodeError:
                    answer_dict["question_options"] = []
            else:
                answer_dict["question_options"] = []
            processed_answers.append(answer_dict)

        paper_info["answers"] = processed_answers
        return paper_info

    async def update_question_score(
        self,
        exam_id: str,
        student_id: int,
        question_id: int,
        score: float,
    ) -> None:
        """更新题目得分"""
        await self.update(
            "exam_record",
            {"score": score},
            QueryOptions(conditions=[
                QueryCondition(field="exam_id", value=exam_id),
                QueryCondition(field="student_id", value=student_id),
                QueryCondition(field="question_id", value=question_id),
            ])
        )

    async def batch_update_scores(
        self,
        exam_id: str,
        student_id: int,
        scores: list[dict],
    ) -> None:
        """批量更新题目得分"""
        for item in scores:
            await self.update_question_score(
                exam_id,
                student_id,
                item["question_id"],
                item["score"]
            )

    async def get_students_by_class_name(self, class_name: str) -> list[dict]:
        """根据班级名称获取学生列表"""
        sql = """
            SELECT s.id, s.sid, s.name
            FROM student s
            JOIN class c ON s.class_id = c.id
            WHERE c.class_name = :class_name
            ORDER BY s.sid ASC
        """
        return await self.execute(sql, {"class_name": class_name}, fetch="all")

