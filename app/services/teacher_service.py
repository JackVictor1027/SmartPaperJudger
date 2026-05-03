"""
教师端业务逻辑服务层

处理教师登录、题库管理、题目管理、考试管理、阅卷、统计分析、作弊处理等业务逻辑
"""
import json
import uuid
import logging
from datetime import datetime
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from database.dao import TeacherQuery, TeacherCreate, ExamQuery, CheatingQuery, StudentQuery
from app.services.ai_grader import (
    grade_description_question, grade_programming_question, AIGradingResult,
)

logger = logging.getLogger(__name__)


class TeacherService:
    """教师端服务类"""

    def __init__(self, session: AsyncSession):
        self.session = session
        self.teacher_query = TeacherQuery(session)
        self.teacher_create = TeacherCreate(session)
        self.exam_query = ExamQuery(session)
        self.cheating_query = CheatingQuery(session)

    # ==================== 认证 ====================

    async def login(self, username: str, password: str) -> dict:
        """教师登录"""
        teacher = await self.teacher_query.find_by_name(username)
        if teacher and await self.teacher_query.verify_password(teacher["id"], password):
            return {
                "access_token": f"teacher_token_{teacher['id']}",
                "token_type": "bearer",
                "user": {
                    "id": teacher["id"],
                    "username": teacher["name"],
                    "name": teacher["name"],
                    "role": "teacher"
                }
            }
        return None

    # ==================== 题库管理 ====================

    async def get_question_banks(self, page: int = 1, page_size: int = 10) -> dict:
        """获取题库分页列表"""
        return await self.teacher_query.get_question_banks_paginated(page, page_size)

    async def create_question_bank(self, author_id: int, name: str, description: str) -> dict:
        """创建题库"""
        exists = await self.teacher_query.check_question_bank_exists(name, author_id)
        if exists:
            return {"error": "题库名称已存在"}

        from database.dao.teacher import QuestionBank
        q_bank = QuestionBank(author_id=author_id, name=name, description=description)
        result = await self.teacher_create.create_question_bank(q_bank)
        return result

    async def delete_question_bank(self, bank_id: int):
        """删除题库"""
        return await self.teacher_create.delete_question_bank(bank_id)

    async def update_question_bank(self, bank_id: int, author_id: int, name: str, description: str):
        """更新题库"""
        from database.dao.teacher import QuestionBank
        q_bank = QuestionBank(author_id=author_id, name=name, description=description)
        return await self.teacher_create.update_question_bank(bank_id, q_bank)

    # ==================== 题目管理 ====================

    async def create_question(self, bank_id: int, q_type: str, description: str,
                              answer: str, options: list = None, analysis: str = None) -> dict:
        """创建题目"""
        valid_types = ["single_choice", "multi_choice", "short_answer", "code"]
        if q_type not in valid_types:
            return {"error": f"无效的题型: {q_type}"}

        if q_type in ["single_choice", "multi_choice"]:
            if not options or len(options) != 4:
                return {"error": f"{q_type}题型必须提供4个选项"}

        pid = f"Q_{uuid.uuid4().hex[:12].upper()}"
        options_json = json.dumps(options, ensure_ascii=False) if options else None

        result = await self.teacher_create.create_question({
            "pid": pid, "description": description, "answer": answer,
            "type": q_type, "options": options_json, "analysis": analysis, "bank_id": bank_id,
        })

        if result:
            result["options"] = options
        return result

    async def get_questions_by_bank(self, bank_id: int) -> list[dict]:
        """获取题库中的所有题目"""
        return await self.teacher_query.get_questions_by_bank(bank_id)

    async def update_question(self, question_id: int, q_type: str, description: str,
                              answer: str, bank_id: int, options: list = None,
                              analysis: str = None):
        """更新题目"""
        valid_types = ["single_choice", "multi_choice", "short_answer", "code"]
        if q_type not in valid_types:
            return {"error": f"无效的题型: {q_type}"}

        if q_type in ["single_choice", "multi_choice"]:
            if not options or len(options) != 4:
                return {"error": f"{q_type}题型必须提供4个选项"}

        from database.dao.teacher import QuestionUpdate
        question = QuestionUpdate(
            description=description, bank_id=bank_id, type=q_type,
            answer=answer, options=options, analysis=analysis,
        )
        result = await self.teacher_create.update_question(question_id, question)
        if result:
            result["options"] = options
        return result

    async def delete_question(self, question_id: int):
        """删除题目"""
        return await self.teacher_create.delete_question(question_id)

    # ==================== 考试管理 ====================

    async def create_exam(self, exam_data: dict) -> dict:
        """创建考试"""
        exam_id = f"E_{uuid.uuid4().hex[:12].upper()}"

        start_time = datetime.strptime(exam_data["start_time"], '%Y-%m-%d %H:%M:%S') if exam_data.get("start_time") else None
        end_time = datetime.strptime(exam_data["end_time"], '%Y-%m-%d %H:%M:%S') if exam_data.get("end_time") else None

        result = await self.teacher_create.create_exam({
            "exam_id": exam_id,
            "exam_name": exam_data["exam_name"],
            "semester": exam_data["semester"],
            "subject": exam_data["subject"],
            "class_name": exam_data["class_name"],
            "description": exam_data.get("description"),
            "start_time": start_time,
            "end_time": end_time,
            "limit_time": exam_data["limit_time"],
            "total_points": exam_data.get("total_points", 100),
            "status": "draft",
            "creator_id": exam_data.get("creator_id"),
        })
        return result

    async def get_exams(self, teacher_id: int = None, status: str = None,
                        page: int = 1, page_size: int = 10) -> dict:
        """获取考试分页列表"""
        return await self.exam_query.get_exams_paginated(teacher_id, status, page, page_size)

    async def get_exam_detail(self, exam_id: int) -> dict:
        """获取考试详情（含题目）"""
        return await self.exam_query.get_exam_detail_with_questions(exam_id)

    async def update_exam(self, exam_id: int, exam_data: dict) -> dict:
        """更新考试基本信息"""
        start_time = datetime.strptime(exam_data["start_time"], '%Y-%m-%d %H:%M:%S') if exam_data.get("start_time") else None
        end_time = datetime.strptime(exam_data["end_time"], '%Y-%m-%d %H:%M:%S') if exam_data.get("end_time") else None

        return await self.teacher_create.update_exam(exam_id, {
            "exam_name": exam_data["exam_name"],
            "description": exam_data.get("description"),
            "semester": exam_data["semester"],
            "subject": exam_data["subject"],
            "class_name": exam_data["class_name"],
            "start_time": start_time,
            "end_time": end_time,
            "limit_time": exam_data["limit_time"],
            "total_points": exam_data.get("total_points", 100),
        })

    async def publish_exam(self, exam_id: int) -> dict:
        """发布考试"""
        exam = await self.exam_query.find_by_db_id(exam_id)
        if not exam:
            return {"error": "考试不存在"}
        if exam["status"] != "draft":
            return {"error": f"只有草稿状态的考试可以发布，当前状态: {exam['status']}"}

        question_count = await self.exam_query.count_exam_questions(exam_id)
        if question_count == 0:
            return {"error": "请先添加题目后再发布考试"}

        result = await self.teacher_create.update_exam(exam_id, {"status": "published"})
        await self.exam_query.create_student_papers(result[0]["id"], result[0]["class_name"])
        return result

    async def delete_exam(self, exam_id: int) -> dict:
        """删除考试"""
        exam = await self.exam_query.find_by_db_id(exam_id)
        if not exam:
            return {"error": "考试不存在"}
        return await self.teacher_create.delete_exam(exam_id)

    async def add_questions_to_exam(self, exam_id: int, question_ids: list[int],
                                     question_points: dict[int, int] = None) -> dict:
        """添加题目到考试"""
        if question_points is None:
            question_points = {}
        count = await self.exam_query.add_questions_to_exam(exam_id, question_ids, question_points)
        if count == 0:
            return {"error": "题目不存在"}
        return {"message": f"成功添加 {count} 道题目", "added_count": count}

    async def remove_question_from_exam(self, exam_id: int, question_id: int) -> dict:
        """从考试中删除题目"""
        await self.exam_query.remove_question_from_exam(exam_id, question_id)
        return {"message": "删除成功"}

    async def update_question_points(self, exam_id: int, question_points: dict[int, int]) -> dict:
        """批量更新题目分值"""
        count = await self.exam_query.update_question_points(exam_id, question_points)
        return {"message": f"成功更新 {count} 道题目的分值", "updated_count": count}

    # ==================== 学生成绩 ====================

    async def get_student_grades(self, class_name: str = None, exam_name: str = None,
                                  semester: str = None, sort_by: str = "score_desc",
                                  page: int = 1, page_size: int = 10) -> dict:
        """获取学生成绩分页列表"""
        result = await self.exam_query.get_student_grades_paginated(
            class_name, exam_name, semester, sort_by, page, page_size
        )
        # 转换字段名以匹配前端
        items = []
        for row in result["items"]:
            items.append({
                "id": row["student_id"],
                "student_id": row["sid"],
                "student_name": row["name"],
                "class_name": row["class_name"],
                "exam_id": row["exam_id"],
                "exam_name": row["exam_name"],
                "subject": row["subject"],
                "semester": row["semester"],
                "score": float(row["total_score"]) if row.get("total_score") is not None else 0.0,
                "rank": row["rank_in_class"] if row.get("rank_in_class") is not None else 0,
            })
        return {"items": items, "total": result["total"], "page": result["page"], "page_size": result["page_size"]}

    async def get_class_exams(self, class_name: str) -> list[dict]:
        """获取班级考试列表"""
        return await self.exam_query.get_class_exams_list(class_name)

    async def get_grades_statistics(self, class_name: str = None, exam_name: str = None,
                                     semester: str = None) -> dict:
        """获取成绩统计数据"""
        result = await self.exam_query.get_grades_statistics(class_name, exam_name, semester)
        return {
            "total_count": result.get("total_count", 0),
            "average_score": float(result.get("average_score", 0)) if result.get("average_score") else 0.0,
            "pass_rate": float(result.get("pass_rate", 0)) if result.get("pass_rate") else 0.0,
            "excellence_rate": float(result.get("excellence_rate", 0)) if result.get("excellence_rate") else 0.0,
        }

    # ==================== 控制台和统计 ====================

    async def get_dashboard_stats(self) -> dict:
        """获取控制台统计数据"""
        return await self.exam_query.get_dashboard_stats()

    async def get_finished_exams(self, class_name: str = None, semester: str = None) -> list[dict]:
        """获取已完成的考试列表"""
        rows = await self.exam_query.get_finished_exams(class_name, semester)
        result = []
        for row in rows:
            exam = dict(row)
            if exam.get("start_time"):
                exam["start_time"] = exam["start_time"].isoformat()
            if exam.get("end_time"):
                exam["end_time"] = exam["end_time"].isoformat()
            result.append(exam)
        return result

    async def get_analytics(self, exam_id: int = None, class_name: str = None,
                             semester: str = None) -> dict:
        """获取数据统计分析"""
        return await self.exam_query.get_analytics(exam_id, class_name, semester)

    # ==================== 阅卷 ====================

    async def get_grading_list(self, exam_id: int, status: str = None) -> dict:
        """获取待阅卷列表"""
        exam = await self.exam_query.find_by_db_id(exam_id)
        if not exam:
            return {"error": "考试不存在"}

        papers = await self.exam_query.get_student_papers_for_grading(exam_id, status=status)
        return {
            "exam_id": exam["exam_id"],
            "exam_name": exam["exam_name"],
            "class_name": exam.get("class_name"),
            "papers": papers
        }

    async def get_student_paper(self, exam_id: int, student_id: int) -> dict:
        """获取学生答卷详情"""
        return await self.exam_query.get_student_paper_detail(exam_id, student_id)

    async def submit_grading_scores(self, exam_id: int, student_id: int,
                                     scores: list[dict]) -> dict:
        """提交阅卷评分"""
        paper_status = await self.exam_query.get_student_paper_status(exam_id, student_id)
        if not paper_status:
            return {"error": "学生答卷不存在"}
        if paper_status != "waiting":
            return {"error": f"只有等待阅卷状态的答卷允许评分，当前状态: {paper_status}"}

        exam_id_str = await self.exam_query.get_exam_id_str(exam_id)
        if not exam_id_str:
            return {"error": "考试不存在"}

        await self.exam_query.batch_update_scores(exam_id_str, student_id, scores)

        new_total_score = await self.exam_query.recalculate_total_score(exam_id_str, student_id)

        await self.exam_query.update_score_summary(
            exam_id=exam_id_str, student_id=student_id,
            total_score=float(new_total_score), rank=None,
            exam_name=None, feedback_url=None
        )

        await self.exam_query.update_student_paper_status(exam_id, student_id, "graded")

        return {
            "message": "阅卷完成",
            "student_id": student_id,
            "total_score": float(new_total_score),
            "status": "graded"
        }

    # ==================== AI阅卷 ====================

    def ai_grade_question(self, question_id: int, question_type: str, question: str,
                          student_answer: str, reference_answer: str,
                          scoring_points: list = None, test_cases: list = None) -> dict:
        """AI评分单道题"""
        try:
            if question_type == "description":
                result = grade_description_question(
                    question=question, answer=student_answer,
                    reference_answer=reference_answer, scoring_points=scoring_points,
                )
            elif question_type == "programming":
                result = grade_programming_question(
                    question=question, answer=student_answer,
                    reference_answer=reference_answer, test_cases=test_cases,
                    scoring_points=scoring_points,
                )
            else:
                return {
                    "success": False, "point": 0.0, "review": "",
                    "details": {}, "error_message": f"不支持的题型: {question_type}"
                }

            result_dict = result.to_dict()
            result_dict["question_id"] = question_id
            return result_dict
        except Exception as e:
            logger.error(f"AI评分失败: {e}", exc_info=True)
            return {
                "question_id": question_id, "success": False, "point": 0.0,
                "review": "", "details": {}, "error_message": f"AI评分服务异常: {str(e)}"
            }

    def ai_grade_batch(self, requests: list[dict]) -> dict:
        """批量AI评分"""
        results = []
        success_count = 0
        failed_count = 0

        for req in requests:
            result = self.ai_grade_question(
                question_id=req.get("question_id"),
                question_type=req.get("question_type"),
                question=req.get("question"),
                student_answer=req.get("student_answer"),
                reference_answer=req.get("reference_answer"),
                scoring_points=req.get("scoring_points"),
                test_cases=req.get("test_cases"),
            )
            results.append(result)
            if result.get("success"):
                success_count += 1
            else:
                failed_count += 1

        return {
            "results": results,
            "total_count": len(requests),
            "success_count": success_count,
            "failed_count": failed_count,
        }

    # ==================== 作弊处理 ====================

    async def get_cheating_records(self, page: int = 1, page_size: int = 10,
                                    exam_id: str = None) -> dict:
        """获取作弊记录列表"""
        return await self.cheating_query.get_cheating_records(
            exam_id=exam_id, page=page, page_size=page_size
        )

    async def delete_cheating_record(self, record_id: int) -> dict:
        """删除作弊记录"""
        await self.cheating_query.delete_cheating_record(record_id)
        return {"message": "删除成功"}

    async def handle_appeal(self, record_id: int, approved: bool, reason: str) -> dict:
        """处理申诉"""
        from database.base import QueryCondition, QueryOptions

        record = await self.cheating_query.select_one(
            "cheating_record",
            QueryOptions(conditions=[QueryCondition(field="id", value=record_id)])
        )
        if not record:
            return {"error": "作弊记录不存在"}

        # cheating_record.student_id 可能是学号字符串，需映射为学生主键
        cheating_key = str(record["student_id"])
        sq = StudentQuery(self.session)
        st_row = await sq.find_by_sid(cheating_key)
        if not st_row and cheating_key.isdigit():
            st_row = await sq.find_by_id(int(cheating_key))
        if not st_row:
            return {"error": "无法关联到学生记录"}
        student_pk = st_row["id"]

        # 检查该学生的申诉当前状态
        existing_appeal = await self.cheating_query.get_appeal_by_student_exam(
            record["exam_id"], student_pk
        )
        if not existing_appeal:
            return {"error": "该学生尚未提交申诉"}
        if existing_appeal["appeal_status"] == "approved":
            return {"error": "该申诉已通过，不可再次更改"}

        ok = await self.cheating_query.handle_appeal(
            exam_id=record["exam_id"],
            student_id=record["student_id"],
            approved=approved,
            reason=reason,
        )
        if not ok:
            return {"error": "无法根据作弊记录关联到学生，申诉处理失败"}

        return {
            "message": "申诉已通过" if approved else "申诉已驳回",
            "record_id": record_id,
            "approved": approved,
        }
