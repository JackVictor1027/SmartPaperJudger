"""
考试相关数据访问模块

负责考试、答卷、成绩、统计分析的数据库操作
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

    # ==================== 基础查询 ====================

    async def find_by_exam_id(self, exam_id: str) -> Optional[dict]:
        """根据 exam_id (字符串) 查询考试"""
        return await self.select_one(
            "exam",
            QueryOptions(conditions=[
                QueryCondition(field="exam_id", value=exam_id)
            ])
        )

    async def find_by_db_id(self, exam_id: int) -> Optional[dict]:
        """根据数据库主键 id 查询考试"""
        return await self.select_one(
            "exam",
            QueryOptions(conditions=[
                QueryCondition(field="id", value=exam_id)
            ])
        )

    async def find_by_db_id_and_class(self, exam_id: int, class_name: str) -> Optional[dict]:
        """根据数据库主键 id 和班级名称查询考试"""
        return await self.select_one(
            "exam",
            QueryOptions(conditions=[
                QueryCondition(field="id", value=exam_id),
                QueryCondition(field="class_name", value=class_name),
            ])
        )

    async def get_exam_id_str(self, exam_db_id: int) -> Optional[str]:
        """获取考试的字符串类型 exam_id"""
        result = await self.find_by_db_id(exam_db_id)
        return result["exam_id"] if result else None

    async def get_questions(self, exam_id: int) -> list[dict]:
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
        exam = await self.find_by_exam_id(exam_id)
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
            QueryOptions(conditions=conditions, order_by="start_time DESC")
        )

    # ==================== 考试列表（分页） ====================

    async def get_exams_paginated(
        self,
        teacher_id: Optional[int] = None,
        status: Optional[str] = None,
        page: int = 1,
        page_size: int = 10,
    ) -> dict:
        """
        获取考试分页列表（教师端）

        Returns:
            {"items": [...], "total": int, "page": int, "page_size": int}
        """
        offset = (page - 1) * page_size
        conditions = []
        params: dict = {"limit": page_size, "offset": offset}

        if teacher_id:
            conditions.append("AND creator_id = :teacher_id")
            params["teacher_id"] = teacher_id
        if status:
            conditions.append("AND status = :status")
            params["status"] = status

        where_clause = " ".join(conditions)

        list_sql = f"""
            SELECT id, exam_id, exam_name, semester, subject, class_name,
                   description, start_time, end_time, limit_time, total_points,
                   status, creator_id
            FROM exam
            WHERE 1=1 {where_clause}
            ORDER BY start_time DESC
            LIMIT :limit OFFSET :offset
        """
        count_sql = f"SELECT COUNT(*) as total FROM exam WHERE 1=1 {where_clause}"

        items = await self.execute(list_sql, params, fetch="all")
        count_params = {k: v for k, v in params.items() if k not in ("limit", "offset")}
        count_result = await self.execute(count_sql, count_params, fetch="one")
        total = count_result["total"] if count_result else 0

        return {"items": items, "total": total, "page": page, "page_size": page_size}

    # ==================== 学生端考试列表 ====================

    async def get_class_exams(self, class_name: str, statuses: list[str]) -> list[dict]:
        """获取指定班级的考试列表"""
        status_placeholders = ", ".join([f":s_{i}" for i in range(len(statuses))])
        params = {"class_name": class_name}
        for i, s in enumerate(statuses):
            params[f"s_{i}"] = s

        sql = f"""
            SELECT id, exam_id, exam_name, description, semester, subject,
                   class_name, start_time, end_time, limit_time, total_points,
                   status, creator_id
            FROM exam
            WHERE class_name = :class_name
              AND status IN ({status_placeholders})
            ORDER BY start_time DESC
        """
        return await self.execute(sql, params, fetch="all")

    # ==================== 考试详情（含题目和分值） ====================

    async def get_exam_detail_with_questions(self, exam_id: int) -> Optional[dict]:
        """获取考试详情（含题目列表）"""
        exam = await self.find_by_db_id(exam_id)
        if not exam:
            return None

        questions_sql = """
            SELECT q.id, q.pid, q.description, q.answer, q.type, q.options,
                   q.analysis, q.bank_id, ep.point
            FROM exam_paper ep
            JOIN question q ON ep.question_id = q.id
            WHERE ep.exam_id = :exam_id
            ORDER BY ep.question_id
        """
        question_rows = await self.execute(questions_sql, {"exam_id": exam_id}, fetch="all")

        questions = []
        for row in question_rows:
            options = json.loads(row["options"]) if row["options"] else []
            questions.append({
                "id": row["id"],
                "pid": row.get("pid"),
                "description": row["description"],
                "content": row["description"],
                "answer": row["answer"],
                "type": row["type"],
                "points": row["point"],
                "options": options,
                "analysis": row["analysis"] or "",
            })

        exam["questions"] = questions
        return exam

    # ==================== 学生端考试详情（含乱序） ====================

    async def get_student_question_order(self, exam_id: int, student_id: int) -> Optional[list[int]]:
        """获取学生的乱序题目排列"""
        sql = """
            SELECT question_order
            FROM student_paper
            WHERE exam_id = :exam_id AND student_id = :student_id
        """
        result = await self.execute(
            sql, {"exam_id": exam_id, "student_id": student_id}, fetch="one"
        )
        if result and result.get("question_order"):
            try:
                return json.loads(result["question_order"])
            except (json.JSONDecodeError, TypeError):
                return None
        return None

    async def get_exam_questions_with_answers(self, exam_id: int) -> dict:
        """
        获取考试的所有题目、分值和正确答案（用于自动判分）

        Returns:
            {question_id: {"point": int, "answer": str, "type": str, "options": list, "analysis": str}}
        """
        sql = """
            SELECT q.id as question_id, q.answer, q.type, q.options, q.analysis, ep.point
            FROM exam_paper ep
            JOIN question q ON ep.question_id = q.id
            WHERE ep.exam_id = :exam_id
            ORDER BY q.id
        """
        rows = await self.execute(sql, {"exam_id": exam_id}, fetch="all")

        questions = {}
        for row in rows:
            options = json.loads(row["options"]) if row["options"] else []
            questions[row["question_id"]] = {
                "point": row["point"],
                "answer": row["answer"],
                "type": row["type"],
                "options": options,
                "analysis": row["analysis"]
            }
        return questions

    async def get_question_description(self, question_id: int) -> Optional[str]:
        """获取题目描述"""
        result = await self.select_one(
            "question",
            QueryOptions(conditions=[QueryCondition(field="id", value=question_id)])
        )
        return result["description"] if result else None

    # ==================== 考试题目管理 ====================

    async def add_questions_to_exam(
        self, exam_id: int, question_ids: list[int], question_points: dict[int, int]
    ) -> int:
        """
        批量添加题目到考试

        Returns:
            成功添加的题目数量
        """
        # 获取题目所属的题库ID
        bank_sql = "SELECT DISTINCT bank_id FROM question WHERE id = ANY(:question_ids)"
        bank_result = await self.execute(
            bank_sql, {"question_ids": question_ids}, fetch="one"
        )
        if not bank_result:
            return 0
        bank_id = bank_result["bank_id"]

        insert_sql = """
            INSERT INTO exam_paper (exam_id, question_id, bank_id, point)
            VALUES (:exam_id, :question_id, :bank_id, :point)
            ON CONFLICT (exam_id, bank_id, question_id) DO UPDATE SET point = :point
        """
        added_count = 0
        for qid in question_ids:
            point = question_points.get(qid, 10)
            try:
                await self.execute(
                    insert_sql,
                    {"exam_id": exam_id, "question_id": qid, "bank_id": bank_id, "point": point},
                    fetch="none"
                )
                added_count += 1
            except Exception:
                pass
        await self._session.commit()
        return added_count

    async def remove_question_from_exam(self, exam_id: int, question_id: int) -> bool:
        """从考试中删除题目，返回是否成功"""
        sql = """
            DELETE FROM exam_paper
            WHERE exam_id = :exam_id AND question_id = :question_id
        """
        await self.execute(sql, {"exam_id": exam_id, "question_id": question_id}, fetch="none")
        await self._session.commit()
        return True

    async def update_question_points(self, exam_id: int, question_points: dict[int, int]) -> int:
        """
        批量更新考试中题目的分值

        Returns:
            更新的题目数量
        """
        update_sql = """
            UPDATE exam_paper SET point = :point
            WHERE exam_id = :exam_id AND question_id = :question_id
        """
        updated_count = 0
        for qid, point in question_points.items():
            await self.execute(
                update_sql,
                {"exam_id": exam_id, "question_id": qid, "point": point},
                fetch="none"
            )
            updated_count += 1
        await self._session.commit()
        return updated_count

    async def count_exam_questions(self, exam_id: int) -> int:
        """统计考试的题目数量"""
        sql = "SELECT COUNT(*) as count FROM exam_paper WHERE exam_id = :exam_id"
        result = await self.execute(sql, {"exam_id": exam_id}, fetch="one")
        return result["count"] if result else 0

    # ==================== 答题和成绩 ====================

    async def submit_answer(
        self, exam_id: str, student_id: int, question_id: int,
        answer: str, score: float,
    ) -> dict:
        """提交答案"""
        return await self.insert(
            "exam_record",
            {"exam_id": exam_id, "student_id": student_id,
             "question_id": question_id, "answer": answer, "score": score},
            returning="*"
        )

    async def update_score_summary(
        self, exam_id: str, student_id: int, total_score: float,
        rank: Optional[int], feedback_url: Optional[str] = None,
        exam_name: Optional[str] = None,
    ) -> None:
        """更新学生成绩汇总（upsert）"""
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
            {"exam_id": exam_id, "student_id": student_id, "total_score": total_score,
             "rank": rank, "feedback_url": feedback_url, "exam_name": exam_name},
            fetch="none"
        )
        await self._session.commit()

    async def recalculate_total_score(self, exam_id_str: str, student_id: int) -> float:
        """重新计算学生总分"""
        sql = """
            SELECT COALESCE(SUM(score), 0) as total_score
            FROM exam_record
            WHERE exam_id = :exam_id AND student_id = :student_id
        """
        result = await self.execute(
            sql, {"exam_id": exam_id_str, "student_id": student_id}, fetch="one"
        )
        return float(result["total_score"]) if result else 0.0

    # ==================== student_paper 管理 ====================

    async def create_student_papers(self, exam_id: int, class_name: str) -> None:
        """为班级中所有学生创建答卷记录（含乱序题目排列）"""
        import random

        check_sql = "SELECT COUNT(*) as count FROM student_paper WHERE exam_id = :exam_id"
        result = await self.execute(check_sql, {"exam_id": exam_id}, fetch="one")
        if result and result["count"] > 0:
            logger.info(f"考试ID {exam_id} 已存在学生答卷记录，跳过创建")
            return

        questions_sql = "SELECT question_id FROM exam_paper WHERE exam_id = :exam_id"
        question_rows = await self.execute(questions_sql, {"exam_id": exam_id}, fetch="all")
        question_ids = [row["question_id"] for row in question_rows]

        students = await self.get_students_by_class_name(class_name)

        for student in students:
            shuffled = question_ids.copy()
            random.shuffle(shuffled)
            insert_sql = """
                INSERT INTO student_paper (exam_id, student_id, status, question_order)
                VALUES (:exam_id, :student_id, 'answering', :question_order)
            """
            await self.execute(
                insert_sql,
                {"exam_id": exam_id, "student_id": student["id"],
                 "question_order": json.dumps(shuffled)},
                fetch="none"
            )
        await self._session.commit()
        logger.info(f"考试ID {exam_id} 已为班级 {class_name} 的 {len(students)} 名学生创建答卷记录")

    async def get_student_paper_status(self, exam_id: int, student_id: int) -> Optional[str]:
        """获取学生答卷状态"""
        sql = "SELECT status FROM student_paper WHERE exam_id = :exam_id AND student_id = :student_id"
        result = await self.execute(sql, {"exam_id": exam_id, "student_id": student_id}, fetch="one")
        return result["status"] if result else None

    async def update_student_paper_status(self, exam_id: int, student_id: int, status: str) -> None:
        """更新学生答卷状态"""
        sql = """
            UPDATE student_paper SET status = :status
            WHERE exam_id = :exam_id AND student_id = :student_id
        """
        await self.execute(sql, {"exam_id": exam_id, "student_id": student_id, "status": status}, fetch="none")
        await self._session.commit()

    async def get_student_papers_for_grading(
        self, exam_id: int, *, status: Optional[str] = None,
    ) -> list[dict]:
        """获取待阅卷的学生答卷列表"""
        conditions = ["sp.exam_id = :exam_id"]
        params: dict = {"exam_id": exam_id}
        if status:
            conditions.append("sp.status = :status")
            params["status"] = status

        where_clause = " AND ".join(conditions)
        sql = f"""
            SELECT sp.id as paper_id, sp.exam_id, sp.student_id, sp.status,
                   s.sid, s.name as student_name, c.class_name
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
            SELECT sp.id as paper_id, sp.exam_id, sp.student_id, sp.status,
                   s.sid, s.name as student_name, c.class_name,
                   e.exam_name, e.subject, e.total_points, e.exam_id as exam_id_str
            FROM student_paper sp
            JOIN student s ON sp.student_id = s.id
            JOIN class c ON s.class_id = c.id
            JOIN exam e ON sp.exam_id = e.id
            WHERE sp.exam_id = :exam_id AND sp.student_id = :student_id
        """
        paper_info = await self.execute(sql, {"exam_id": exam_id, "student_id": student_id}, fetch="one")
        if not paper_info:
            return None

        answers_sql = """
            SELECT er.id as record_id, er.question_id, er.answer as student_answer,
                   er.score, er.submitted_at,
                   q.description as question_description, q.type as question_type,
                   q.options as question_options, q.analysis as question_analysis,
                   ep.point as max_point, q.answer as correct_answer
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

        processed_answers = []
        for ans in raw_answers:
            answer_dict = dict(ans)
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
        self, exam_id: str, student_id: int, question_id: int, score: float,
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
        self, exam_id: str, student_id: int, scores: list[dict],
    ) -> None:
        """批量更新题目得分"""
        for item in scores:
            await self.update_question_score(exam_id, student_id, item["question_id"], item["score"])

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

    # ==================== 学生端回顾数据 ====================

    async def get_student_review_data(self, exam_id: int, student_id: int) -> Optional[dict]:
        """获取学生考试回顾数据"""
        # 获取考试信息
        exam_sql = """
            SELECT id, exam_id, exam_name, subject, semester, total_points, status, start_time, end_time
            FROM exam WHERE id = :exam_id
        """
        exam_row = await self.execute(exam_sql, {"exam_id": exam_id}, fetch="one")
        if not exam_row:
            return None

        # 获取学生信息
        student_sql = """
            SELECT sid, name, c.class_name
            FROM student s JOIN class c ON s.class_id = c.id
            WHERE s.id = :student_id
        """
        student_row = await self.execute(student_sql, {"student_id": student_id}, fetch="one")
        if not student_row:
            return None

        # 获取答题记录
        answers_sql = """
            SELECT er.id as record_id, er.question_id, er.answer as student_answer,
                   er.score, er.submitted_at,
                   q.description as question_description, q.type as question_type,
                   q.answer as correct_answer, q.options, q.analysis,
                   ep.point as max_point
            FROM exam_record er
            JOIN question q ON er.question_id = q.id
            JOIN exam_paper ep ON ep.exam_id = :exam_id AND ep.question_id = q.id
            WHERE er.exam_id = :exam_code AND er.student_id = :student_id
            ORDER BY q.id
        """
        answer_rows = await self.execute(
            answers_sql,
            {"exam_id": exam_id, "exam_code": exam_row["exam_id"], "student_id": student_id},
            fetch="all"
        )

        answers = []
        for row in answer_rows:
            options = json.loads(row["options"]) if row["options"] else []
            answers.append({
                "record_id": row["record_id"],
                "question_id": row["question_id"],
                "student_answer": row["student_answer"] or "",
                "score": float(row["score"]) if row["score"] is not None else 0.0,
                "submitted_at": row["submitted_at"].isoformat() if row["submitted_at"] else None,
                "question_description": row["question_description"],
                "question_type": row["question_type"],
                "max_point": row["max_point"],
                "correct_answer": row["correct_answer"],
                "options": options,
                "analysis": row["analysis"]
            })

        total_score = sum(ans["score"] for ans in answers)

        return {
            "exam": exam_row,
            "student": student_row,
            "answers": answers,
            "total_score": total_score,
        }

    async def get_student_exam_records(self, student_id: int) -> list[dict]:
        """获取学生的考试记录列表（含成绩和答卷状态）"""
        sql = """
            SELECT
                e.id as exam_id, e.exam_id as exam_code, e.exam_name as exam_title,
                e.subject as exam_subject, e.start_time as exam_start_time,
                e.limit_time as exam_duration, e.total_points as exam_total_points,
                e.status as exam_status,
                ess.total_score, ess.rank_in_class,
                er.submitted_at, sp.status as paper_status
            FROM exam_score_summary ess
            JOIN exam e ON ess.exam_id = e.exam_id
            LEFT JOIN (
                SELECT exam_id, student_id, MIN(submitted_at) as submitted_at
                FROM exam_record GROUP BY exam_id, student_id
            ) er ON ess.exam_id = er.exam_id AND ess.student_id = er.student_id
            LEFT JOIN student_paper sp ON sp.exam_id = e.id AND sp.student_id = ess.student_id
            WHERE ess.student_id = :student_id
            ORDER BY e.start_time DESC
        """
        return await self.execute(sql, {"student_id": student_id}, fetch="all")

    # ==================== 统计分析 ====================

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
            SELECT COUNT(*) as total_count, AVG(total_score) as avg_score,
                   MAX(total_score) as max_score, MIN(total_score) as min_score,
                   STDDEV(total_score) as stddev_score
            FROM exam_score_summary WHERE exam_id = :exam_id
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
            FROM exam_score_summary WHERE exam_id = :exam_id
            GROUP BY grade
            ORDER BY CASE grade WHEN '优秀' THEN 1 WHEN '良好' THEN 2
                     WHEN '中等' THEN 3 WHEN '及格' THEN 4 ELSE 5 END
        """
        return await self.execute(sql, {"exam_id": exam_id}, fetch="all")

    async def get_question_scores(self, exam_id: str) -> list[dict]:
        """获取题目得分统计"""
        sql = """
            SELECT er.question_id, q.description, q.type, q.point as max_point,
                   AVG(er.score) as avg_score, COUNT(*) as answer_count
            FROM exam_record er
            JOIN question q ON er.question_id = q.id
            WHERE er.exam_id = :exam_id
            GROUP BY er.question_id, q.description, q.type, q.point
            ORDER BY er.question_id
        """
        return await self.execute(sql, {"exam_id": exam_id}, fetch="all")

    async def get_dashboard_stats(self) -> dict:
        """获取控制台统计数据"""
        total_exams = await self.count("exam")
        total_students = await self.count("student")

        graded_sql = "SELECT COUNT(*) as count FROM student_paper WHERE status IN ('graded', 'judged')"
        graded_result = await self.execute(graded_sql, fetch="one")
        graded_papers = graded_result["count"] if graded_result else 0

        pending_sql = "SELECT COUNT(*) as count FROM student_paper WHERE status = 'waiting'"
        pending_result = await self.execute(pending_sql, fetch="one")
        pending_papers = pending_result["count"] if pending_result else 0

        return {
            "total_exams": total_exams,
            "total_students": total_students,
            "graded_papers": graded_papers,
            "pending_papers": pending_papers,
        }

    async def get_student_grades_paginated(
        self,
        class_name: Optional[str] = None,
        exam_name: Optional[str] = None,
        semester: Optional[str] = None,
        sort_by: str = "score_desc",
        page: int = 1,
        page_size: int = 10,
    ) -> dict:
        """获取学生成绩分页列表（教师端）"""
        offset = (page - 1) * page_size
        conditions = []
        params: dict = {"limit": page_size, "offset": offset}

        if class_name:
            conditions.append("AND c.class_name = :class_name")
            params["class_name"] = class_name
        if exam_name:
            conditions.append("AND e.exam_name = :exam_name")
            params["exam_name"] = exam_name
        if semester:
            conditions.append("AND e.semester = :semester")
            params["semester"] = semester

        where_clause = " ".join(conditions)

        order_by = "ORDER BY "
        if sort_by == "score_desc":
            order_by += "CAST(ess.total_score AS DECIMAL) DESC"
        elif sort_by == "score_asc":
            order_by += "CAST(ess.total_score AS DECIMAL) ASC"
        elif sort_by == "student_id":
            order_by += "s.sid ASC"
        else:
            order_by += "e.start_time DESC, CAST(ess.total_score AS DECIMAL) DESC"

        list_sql = f"""
            SELECT ess.exam_id, ess.student_id, ess.total_score, ess.rank_in_class,
                   s.sid, s.name, c.class_name, e.exam_name, e.subject, e.semester, e.start_time
            FROM exam_score_summary ess
            JOIN student s ON ess.student_id = s.id
            JOIN class c ON s.class_id = c.id
            JOIN exam e ON ess.exam_id = e.exam_id
            WHERE 1=1 {where_clause}
            {order_by}
            LIMIT :limit OFFSET :offset
        """
        count_sql = f"""
            SELECT COUNT(*) as total
            FROM exam_score_summary ess
            JOIN student s ON ess.student_id = s.id
            JOIN class c ON s.class_id = c.id
            JOIN exam e ON ess.exam_id = e.exam_id
            WHERE 1=1 {where_clause}
        """

        items = await self.execute(list_sql, params, fetch="all")
        count_params = {k: v for k, v in params.items() if k not in ("limit", "offset")}
        count_result = await self.execute(count_sql, count_params, fetch="one")
        total = count_result["total"] if count_result else 0

        return {"items": items, "total": total, "page": page, "page_size": page_size}

    async def get_class_exams_list(self, class_name: str) -> list[dict]:
        """获取班级考试列表（去重）"""
        sql = """
            SELECT DISTINCT exam_id, exam_name, subject, semester
            FROM exam WHERE class_name = :class_name
        """
        return await self.execute(sql, {"class_name": class_name}, fetch="all")

    async def get_grades_statistics(
        self,
        class_name: Optional[str] = None,
        exam_name: Optional[str] = None,
        semester: Optional[str] = None,
    ) -> dict:
        """获取成绩统计数据"""
        conditions = []
        params: dict = {}

        if class_name:
            conditions.append("AND c.class_name = :class_name")
            params["class_name"] = class_name
        if exam_name:
            conditions.append("AND ess.exam_name = :exam_name")
            params["exam_name"] = exam_name
        if semester:
            conditions.append("AND e.semester = :semester")
            params["semester"] = semester

        where_clause = " ".join(conditions)

        sql = f"""
            SELECT
                COUNT(*) as total_count,
                COALESCE(AVG(ess.total_score), 0) as average_score,
                COALESCE(
                    COUNT(CASE WHEN ess.total_score >= 60 THEN 1 END) * 100.0 / NULLIF(COUNT(*), 0), 0
                ) as pass_rate,
                COALESCE(
                    COUNT(CASE WHEN ess.total_score >= 90 THEN 1 END) * 100.0 / NULLIF(COUNT(*), 0), 0
                ) as excellence_rate
            FROM exam_score_summary ess
            JOIN student s ON ess.student_id = s.id
            JOIN class c ON s.class_id = c.id
            JOIN exam e ON ess.exam_name = e.exam_name
            WHERE 1=1 {where_clause}
        """
        result = await self.execute(sql, params, fetch="one")
        return result if result else {
            "total_count": 0, "average_score": 0.0, "pass_rate": 0.0, "excellence_rate": 0.0
        }

    async def get_finished_exams(
        self, class_name: Optional[str] = None, semester: Optional[str] = None,
    ) -> list[dict]:
        """获取已完成的考试列表"""
        conditions = ["AND e.status = 'finished'"]
        params: dict = {}
        if class_name:
            conditions.append("AND e.class_name = :class_name")
            params["class_name"] = class_name
        if semester:
            conditions.append("AND e.semester = :semester")
            params["semester"] = semester

        where_clause = " ".join(conditions)
        sql = f"""
            SELECT e.id, e.exam_id, e.exam_name, e.class_name, e.semester,
                   e.subject, e.start_time, e.end_time
            FROM exam e WHERE 1=1 {where_clause}
            ORDER BY e.start_time DESC
        """
        return await self.execute(sql, params, fetch="all")

    async def get_analytics(
        self,
        exam_id: Optional[int] = None,
        class_name: Optional[str] = None,
        semester: Optional[str] = None,
    ) -> dict:
        """
        获取数据统计分析

        Returns:
            {"overview": dict, "score_distribution": list, "score_trend": list,
             "question_accuracy": list, "class_participation": list}
        """
        # 构建查询条件
        conditions = ["AND e.status = 'finished'"]
        exam_params: dict = {}

        if exam_id:
            conditions.append("AND e.id = :exam_id")
            exam_params["exam_id"] = exam_id
        else:
            if class_name:
                conditions.append("AND e.class_name = :class_name")
                exam_params["class_name"] = class_name
            if semester:
                conditions.append("AND e.semester = :semester")
                exam_params["semester"] = semester

        exam_where = " ".join(conditions)

        # 获取考试列表
        exam_list_sql = f"""
            SELECT e.id, e.exam_id, e.exam_name, e.class_name, e.semester,
                   e.subject, e.start_time
            FROM exam e WHERE 1=1 {exam_where}
            ORDER BY e.start_time DESC
        """
        exam_rows = await self.execute(exam_list_sql, exam_params, fetch="all")

        if not exam_rows:
            return {
                "overview": {"total_exams": 0, "total_students": 0, "average_score": 0.0, "pass_rate": 0.0},
                "score_distribution": [], "score_trend": [],
                "question_accuracy": [], "class_participation": [],
            }

        exam_ids = [row["exam_id"] for row in exam_rows]

        # 1. 概览
        overview_sql = """
            SELECT COUNT(DISTINCT e.id) as total_exams,
                   COUNT(DISTINCT ess.student_id) as total_students,
                   COALESCE(AVG(ess.total_score), 0) as average_score,
                   COALESCE(
                       COUNT(CASE WHEN ess.total_score >= 60 THEN 1 END) * 100.0 / NULLIF(COUNT(*), 0), 0
                   ) as pass_rate
            FROM exam e
            LEFT JOIN exam_score_summary ess ON e.exam_id = ess.exam_id
            WHERE e.exam_id = ANY(:exam_ids)
        """
        overview_row = await self.execute(overview_sql, {"exam_ids": exam_ids}, fetch="one")

        # 2. 成绩分布
        dist_sql = """
            SELECT score_range, counts FROM (
                SELECT
                    CASE
                        WHEN ess.total_score >= 90 THEN '90-100'
                        WHEN ess.total_score >= 80 THEN '80-89'
                        WHEN ess.total_score >= 70 THEN '70-79'
                        WHEN ess.total_score >= 60 THEN '60-69'
                        ELSE '0-59'
                    END as score_range,
                    COUNT(*) as counts
                FROM exam_score_summary ess
                WHERE ess.exam_id = ANY(:exam_ids) AND ess.total_score IS NOT NULL
                GROUP BY score_range
            ) AS t
            ORDER BY CASE score_range WHEN '90-100' THEN 1 WHEN '80-89' THEN 2
                     WHEN '70-79' THEN 3 WHEN '60-69' THEN 4 ELSE 5 END
        """
        dist_rows = await self.execute(dist_sql, {"exam_ids": exam_ids}, fetch="all")
        score_distribution = [{"range": r["score_range"], "count": r["counts"]} for r in dist_rows]

        # 3. 成绩趋势
        trend_sql = """
            SELECT TO_CHAR(e.start_time, 'YYYY-MM-DD') as date, e.exam_name,
                   COALESCE(AVG(ess.total_score), 0) as average_score
            FROM exam e
            LEFT JOIN exam_score_summary ess ON e.exam_id = ess.exam_id
            WHERE e.exam_id = ANY(:exam_ids) AND e.start_time IS NOT NULL
            GROUP BY e.start_time, e.exam_name, date
            ORDER BY e.start_time ASC
        """
        trend_rows = await self.execute(trend_sql, {"exam_ids": exam_ids}, fetch="all")
        score_trend = [
            {"date": r["date"], "exam_name": r["exam_name"], "average_score": float(r["average_score"])}
            for r in trend_rows
        ]

        # 4. 题目正确率
        accuracy_sql = """
            SELECT q.type as question_type,
                   COALESCE(AVG(CASE WHEN er.answer = q.answer THEN 100.0 ELSE 0.0 END), 0) as accuracy
            FROM exam e
            JOIN exam_paper ep ON e.id = ep.exam_id
            JOIN question q ON ep.question_id = q.id
            LEFT JOIN exam_record er ON e.exam_id = er.exam_id AND q.id = er.question_id
            WHERE e.exam_id = ANY(:exam_ids)
            GROUP BY q.type
        """
        accuracy_rows = await self.execute(accuracy_sql, {"exam_ids": exam_ids}, fetch="all")
        question_accuracy = [
            {"question_type": r["question_type"], "accuracy": float(r["accuracy"])}
            for r in accuracy_rows
        ]

        # 5. 班级参与率
        participation_sql = """
            SELECT c.class_name,
                   COALESCE(
                       COUNT(DISTINCT er.student_id) * 100.0 / NULLIF(
                           (SELECT COUNT(*) FROM student s2 WHERE s2.class_id = c.id), 0
                       ), 0
                   ) as participation_rate
            FROM exam e
            JOIN class c ON e.class_name = c.class_name
            LEFT JOIN exam_record er ON e.exam_id = er.exam_id
            WHERE e.exam_id = ANY(:exam_ids)
            GROUP BY c.class_name, c.id
            ORDER BY participation_rate DESC
        """
        participation_rows = await self.execute(participation_sql, {"exam_ids": exam_ids}, fetch="all")
        class_participation = [
            {"class_name": r["class_name"], "participation_rate": float(r["participation_rate"])}
            for r in participation_rows
        ]

        return {
            "overview": {
                "total_exams": overview_row["total_exams"] if overview_row else 0,
                "total_students": overview_row["total_students"] if overview_row else 0,
                "average_score": float(overview_row["average_score"]) if overview_row and overview_row["average_score"] else 0.0,
                "pass_rate": float(overview_row["pass_rate"]) if overview_row and overview_row["pass_rate"] else 0.0,
            },
            "score_distribution": score_distribution,
            "score_trend": score_trend,
            "question_accuracy": question_accuracy,
            "class_participation": class_participation,
        }

    async def update_status(self, exam_id: str, status: str) -> bool:
        """更新考试状态（按 exam_id 字符串）"""
        await self.update(
            "exam",
            {"status": status},
            QueryOptions(conditions=[QueryCondition(field="exam_id", value=exam_id)])
        )
        return True
