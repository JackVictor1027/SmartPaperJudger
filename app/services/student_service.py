"""
学生端业务逻辑服务层

处理学生登录、考试、提交答案、回顾、作弊记录等业务逻辑
"""
import json
import logging
from datetime import datetime
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from database.dao import StudentQuery, ExamQuery, CheatingQuery

logger = logging.getLogger(__name__)


def compare_answer(student_answer: str, correct_answer: str, question_type: str) -> bool:
    """
    比较学生答案与正确答案（客观题自动判分）

    - single_choice: 直接比较
    - multi_choice: 排序后比较（处理 "A,B" vs "B,A"）
    """
    if not student_answer or not correct_answer:
        return False
    student_answer = student_answer.strip()
    correct_answer = correct_answer.strip()

    if question_type == "multi_choice":
        student_set = set(sorted(student_answer.replace(" ", "").split(",")))
        correct_set = set(sorted(correct_answer.replace(" ", "").split(",")))
        return student_set == correct_set
    elif question_type == "single_choice":
        return student_answer == correct_answer
    return False


class StudentService:
    """学生端服务类"""

    def __init__(self, session: AsyncSession):
        self.session = session
        self.student_query = StudentQuery(session)
        self.exam_query = ExamQuery(session)
        self.cheating_query = CheatingQuery(session)

    # ==================== 认证 ====================

    async def login(self, username: str, password: str) -> dict:
        """学生登录，返回 token 和用户信息"""
        student = await self.student_query.find_by_sid(username)
        if not student:
            student = await self.student_query.find_by_name(username)

        if student and await self.student_query.verify_password(student["id"], password):
            return {
                "access_token": f"student_token_{student['id']}",
                "token_type": "bearer",
                "user": {
                    "id": student["id"],
                    "username": student["sid"],
                    "name": student["name"],
                    "role": "student"
                }
            }
        return None

    # ==================== 考试列表 ====================

    async def get_exams(self, student_id: int) -> list[dict]:
        """获取学生可参加的考试列表"""
        class_name = await self.student_query.get_class_name(student_id)
        if not class_name:
            return None  # 表示学生未分配班级

        exams = await self.exam_query.get_class_exams(
            class_name, ["published", "ongoing", "finished"]
        )

        result = []
        for exam in exams:
            submitted = await self.student_query.has_submitted_exam(exam["exam_id"], student_id)
            exam_dict = dict(exam)
            exam_dict["submitted"] = submitted
            if exam_dict.get("start_time"):
                exam_dict["start_time"] = exam_dict["start_time"].isoformat()
            if exam_dict.get("end_time"):
                exam_dict["end_time"] = exam_dict["end_time"].isoformat()
            result.append(exam_dict)
        return result

    # ==================== 考试详情 ====================

    async def get_exam_detail(self, student_id: int, exam_id: int) -> dict:
        """获取考试详情（考试期间可看到题目）"""
        class_name = await self.student_query.get_class_name(student_id)
        if not class_name:
            return None

        exam = await self.exam_query.find_by_db_id_and_class(exam_id, class_name)
        if not exam:
            return None

        submitted = await self.student_query.has_submitted_exam(exam["exam_id"], student_id)

        response = dict(exam)
        response["submitted"] = submitted
        if response.get("start_time"):
            response["start_time"] = response["start_time"].isoformat()
        if response.get("end_time"):
            response["end_time"] = response["end_time"].isoformat()

        # 考试进行中才返回题目
        now = datetime.now()
        start_time = exam.get("start_time")
        end_time = exam.get("end_time")

        if start_time and end_time and start_time <= now < end_time:
            questions = await self.exam_query.get_questions(exam_id)
            shuffled_ids = await self.exam_query.get_student_question_order(exam_id, student_id)

            question_map = {}
            for q in questions:
                options = json.loads(q["options"]) if q.get("options") else []
                question_map[q["id"]] = {
                    "id": q["id"],
                    "pid": q.get("pid"),
                    "content": q["description"],
                    "description": q["description"],
                    "type": q["type"],
                    "points": q.get("point"),
                    "options": options,
                    "answer": q["answer"],
                    "analysis": q.get("analysis"),
                    "bank_id": q.get("bank_id"),
                }

            questions_list = []
            if shuffled_ids:
                for qid in shuffled_ids:
                    if qid in question_map:
                        questions_list.append(question_map[qid])
                for qid in question_map:
                    if qid not in shuffled_ids:
                        questions_list.append(question_map[qid])
            else:
                questions_list = list(question_map.values())

            response["questions"] = questions_list

        return response

    # ==================== 开始考试 ====================

    async def start_exam(self, student_id: int, exam_id: int) -> dict:
        """验证并开始考试"""
        class_name = await self.student_query.get_class_name(student_id)
        if not class_name:
            return {"error": "学生未分配班级"}

        exam = await self.exam_query.find_by_db_id_and_class(exam_id, class_name)
        if not exam:
            return {"error": "考试不存在或无权访问"}

        now = datetime.now()
        start_time = exam.get("start_time")
        end_time = exam.get("end_time")

        if not start_time or not end_time:
            return {"error": "考试时间未设置"}
        if now < start_time:
            return {"error": "考试尚未开始"}
        if now >= end_time:
            return {"error": "考试已结束"}

        return {"message": "可以开始考试", "exam_id": exam_id, "exam_name": exam["exam_name"]}

    # ==================== 提交答案 ====================

    async def submit_exam(self, student_id: int, exam_id: int, answers: list[dict]) -> dict:
        """提交考试答案并计算得分"""
        class_name = await self.student_query.get_class_name(student_id)
        if not class_name:
            return {"error": "学生未分配班级"}

        exam = await self.exam_query.find_by_db_id_and_class(exam_id, class_name)
        if not exam:
            return {"error": "考试不存在或无权访问"}

        questions_data = await self.exam_query.get_exam_questions_with_answers(exam_id)
        if not questions_data:
            return {"error": "考试没有题目"}

        # 计算得分
        total_score = await self._calculate_and_save_scores(
            student_id, exam["exam_id"], answers, questions_data
        )

        # 更新成绩汇总
        await self.exam_query.update_score_summary(
            exam_id=exam["exam_id"],
            student_id=student_id,
            total_score=total_score,
            rank=None,
            feedback_url=None,
            exam_name=exam["exam_name"]
        )

        # 更新答卷状态
        await self.exam_query.update_student_paper_status(exam_id, student_id, "waiting")

        return {
            "message": "提交成功",
            "total_score": total_score,
            "exam_id": exam["exam_id"],
            "exam_name": exam["exam_name"]
        }

    async def _calculate_and_save_scores(
        self, student_id: int, exam_id_str: str,
        student_answers: list[dict], questions_data: dict
    ) -> float:
        """计算每题得分并保存到 exam_record"""
        from app.services.ai_grader import grade_description_question, grade_programming_question

        total_score = 0.0
        student_answer_dict = {ans["question_id"]: ans.get("answer", "") for ans in student_answers}

        for question_id, q_data in questions_data.items():
            student_answer = student_answer_dict.get(question_id, "")
            correct_answer = q_data["answer"]
            point = q_data["point"]
            question_type = q_data["type"]

            if question_type in ["single_choice", "multi_choice"]:
                score = float(point) if compare_answer(student_answer, correct_answer, question_type) else 0.0
            elif question_type == "short_answer":
                score = await self._grade_subjective(
                    question_id, student_answer, correct_answer, point, "description"
                )
            elif question_type == "code":
                score = await self._grade_subjective(
                    question_id, student_answer, correct_answer, point, "programming"
                )
            else:
                score = 0.0

            total_score += score
            await self.exam_query.submit_answer(
                exam_id=exam_id_str, student_id=student_id,
                question_id=question_id, answer=student_answer, score=score
            )

        return total_score

    async def _grade_subjective(
        self, question_id: int, student_answer: str,
        correct_answer: str, point: float, grade_type: str
    ) -> float:
        """AI阅卷主观题"""
        from app.services.ai_grader import grade_description_question, grade_programming_question

        if not student_answer or not student_answer.strip():
            return 0.0

        question_desc = await self.exam_query.get_question_description(question_id)

        if grade_type == "description":
            ai_result = grade_description_question(
                question=question_desc, answer=student_answer, reference_answer=correct_answer
            )
        else:
            ai_result = grade_programming_question(
                question=question_desc, answer=student_answer, reference_answer=correct_answer
            )

        if ai_result.success:
            score = (ai_result.point / 100.0) * float(point)
            return max(0.0, min(score, float(point)))
        return 0.0

    # ==================== 考试回顾 ====================

    async def get_exam_review(self, student_id: int, exam_id: int) -> dict:
        """获取考试回顾数据"""
        class_name = await self.student_query.get_class_name(student_id)
        if not class_name:
            return {"error": "学生未分配班级"}

        exam = await self.exam_query.find_by_db_id_and_class(exam_id, class_name)
        if not exam:
            return {"error": "考试不存在或无权访问"}

        paper_status = await self.exam_query.get_student_paper_status(exam_id, student_id)
        if paper_status not in ["graded", "judged"]:
            return {"error": f"答卷尚未阅卷完成，当前状态: {paper_status or '未提交'}"}

        review_data = await self.exam_query.get_student_review_data(exam_id, student_id)
        if not review_data:
            return {"error": "回顾数据不存在"}

        exam_row = review_data["exam"]
        student_row = review_data["student"]
        answers = review_data["answers"]
        total_score = review_data["total_score"]

        return {
            "exam_id": exam_row["id"],
            "exam_code": exam_row["exam_id"],
            "exam_name": exam_row["exam_name"],
            "subject": exam_row["subject"],
            "semester": exam_row["semester"],
            "total_points": exam_row["total_points"],
            "score": total_score,
            "status": exam_row["status"],
            "paper_status": paper_status,
            "start_time": exam_row["start_time"].isoformat() if exam_row.get("start_time") else None,
            "end_time": exam_row["end_time"].isoformat() if exam_row.get("end_time") else None,
            "student_id": student_id,
            "sid": student_row["sid"],
            "student_name": student_row["name"],
            "class_name": student_row["class_name"],
            "answers": answers
        }

    # ==================== 考试记录 ====================

    async def get_exam_records(self, student_id: int) -> list[dict]:
        """获取学生的考试记录列表"""
        rows = await self.exam_query.get_student_exam_records(student_id)

        records = []
        for row in rows:
            record = dict(row)
            if record.get("exam_start_time"):
                record["exam_start_time"] = record["exam_start_time"].isoformat()
            if record.get("submitted_at"):
                record["submitted_at"] = record["submitted_at"].isoformat()
            record["id"] = record["exam_id"]
            record["student_id"] = student_id
            record["score"] = float(record["total_score"]) if record.get("total_score") is not None else None
            record["status"] = record.get("exam_status")
            records.append(record)
        return records

    # ==================== 作弊记录 ====================

    async def get_cheating_records(self, student_id: int) -> list[dict]:
        """获取学生作弊记录"""
        row = await self.student_query.find_by_id(student_id)
        if not row or not row.get("sid"):
            return None
        sid = str(row["sid"])
        return await self.cheating_query.get_student_cheating_records(sid)

    async def submit_appeal(self, student_id: int, sid: str, record_id: int, reason: str) -> dict:
        """提交作弊申诉"""
        from database.base import QueryCondition, QueryOptions

        record = await self.cheating_query.select_one(
            "cheating_record",
            QueryOptions(conditions=[
                QueryCondition(field="id", value=record_id),
                QueryCondition(field="student_id", value=sid),
            ])
        )
        if not record:
            return {"error": "作弊记录不存在"}

        existing_appeal = await self.cheating_query.get_appeal_by_student_exam(
            record["exam_id"], student_id
        )
        if existing_appeal:
            if existing_appeal["appeal_status"] == "approved":
                return {"error": "申诉已通过，无需再次申诉"}
            if existing_appeal["appeal_status"] == "pending":
                return {"error": "您已经提交过申诉，请等待处理结果"}
            # 驳回后允许重新申诉：更新已有记录
            await self.cheating_query.update(
                "appeal_record",
                {
                    "appeal_text": reason,
                    "appeal_status": "pending",
                    "appeal_time": datetime.now(),
                },
                QueryOptions(conditions=[
                    QueryCondition(field="id", value=existing_appeal["id"]),
                ]),
            )
            return {
                "id": existing_appeal["id"],
                "cheating_record_id": record_id,
                "student_id": student_id,
                "reason": reason,
                "status": "pending",
                "created_at": str(datetime.now()),
            }

        appeal = await self.cheating_query.submit_appeal({
            "exam_id": record["exam_id"],
            "student_id": student_id,
            "appeal_text": reason,
            "appeal_status": "pending",
        })

        return {
            "id": appeal["id"],
            "cheating_record_id": record_id,
            "student_id": student_id,
            "reason": reason,
            "status": "pending",
            "created_at": str(appeal["appeal_time"]) if appeal.get("appeal_time") else "",
        }

    # ==================== 行为事件 ====================

    async def report_behavior_event(self, student_id: int, sid: str, event_data: dict) -> dict:
        """报告考生行为事件（动态作弊监测）"""
        import importlib
        from database.base import QueryCondition, QueryOptions
        from .cheating_monitor import get_dynamic_detector

        dynamic_detector_mod = importlib.import_module("app.modules.AI-cheating_monitor.dynamic_detector")
        BehaviorEvent = dynamic_detector_mod.BehaviorEvent

        exam_id_int = event_data.get("exam_id")
        event_type = event_data.get("event_type")
        details = event_data.get("details", "")

        if not exam_id_int or not event_type:
            return {"error": "缺少必要参数"}

        # 将整数 exam_id 转换为字符串格式的 exam_id（如 'E_XXX'）
        exam_id_str = await self.exam_query.get_exam_id_str(exam_id_int)
        if not exam_id_str:
            return {"error": "考试不存在"}

        detector = get_dynamic_detector()
        if detector:
            event = BehaviorEvent(
                student_id=student_id, exam_id=exam_id_str,
                event_type=event_type, timestamp=datetime.now(), details=details,
            )
            result = detector.record_event(event)

            if result:
                try:
                    # 对于 no_face 事件，检查是否已存在记录
                    if result.event_type == "no_face":
                        existing_record = await self.cheating_query.select_one(
                            "cheating_record",
                            QueryOptions(conditions=[
                                QueryCondition(field="exam_id", value=exam_id_str),
                                QueryCondition(field="student_id", value=str(sid)),
                                QueryCondition(field="description", operator="LIKE", value="%摄像头未检测到人脸%"),
                            ])
                        )

                        record_data = {
                            "exam_id": result.exam_id,
                            "student_id": str(sid),
                            "capture_time": result.detected_at,
                            "description": result.description,
                            "punishment": "待教师审核",
                            "report_url": result.details,
                        }

                        if existing_record:
                            # 更新已存在的记录
                            await self.cheating_query.update(
                                "cheating_record",
                                record_data,
                                QueryOptions(conditions=[
                                    QueryCondition(field="id", value=existing_record["id"]),
                                ])
                            )
                            logger.info(f"更新学生 {sid} 在考试 {exam_id_str} 的 no_face 作弊记录")
                        else:
                            # 插入新记录
                            await self.cheating_query.insert_cheating_record(record_data)
                            logger.info(f"插入学生 {sid} 在考试 {exam_id_str} 的 no_face 作弊记录")
                    else:
                        # 其他事件类型直接插入
                        await self.cheating_query.insert_cheating_record({
                            "exam_id": result.exam_id,
                            "student_id": str(sid),
                            "capture_time": result.detected_at,
                            "description": result.description,
                            "punishment": "待教师审核",
                            "report_url": result.details,
                        })
                except Exception as e:
                    logger.error(f"记录动态监测结果失败: {e}")

                return {
                    "detected": True,
                    "risk_level": result.risk_level,
                    "description": result.description,
                }

        return {"detected": False}
