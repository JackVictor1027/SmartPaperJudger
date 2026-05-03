"""
教师端 API 路由模块

职责：接收前端请求，调用 services 层处理业务逻辑，返回响应
"""
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Literal, Optional, List, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_session
from app.services.teacher_service import TeacherService

import logging
logger = logging.getLogger(__name__)
router = APIRouter(prefix="/teacher", tags=["teacher"])


# ==================== 请求体模型 ====================
class LoginRequest(BaseModel):
    username: str
    password: str
    role: Literal["teacher", "student"]


class QuestionBank(BaseModel):
    author_id: int
    name: str
    description: str


class QuestionCreate(BaseModel):
    bank_id: int
    type: str
    description: str
    options: Optional[list[str]] = None
    answer: str
    analysis: Optional[str] = None

    class Config:
        json_schema_extra = {
            "example": {
                "bank_id": 1, "type": "single_choice",
                "description": "Python中哪个关键字用于定义函数？",
                "options": ["func", "def", "function", "define"],
                "answer": "B", "analysis": "def是Python中定义函数的关键字"
            }
        }


class QuestionUpdate(BaseModel):
    description: str
    bank_id: int
    type: str
    options: Optional[list[str]] = None
    answer: str
    analysis: Optional[str] = None


class ExamCreate(BaseModel):
    exam_name: str
    description: Optional[str] = None
    semester: str
    subject: str
    class_name: str
    start_time: str
    end_time: Optional[str] = None
    limit_time: int
    total_points: int = 100
    creator_id: Optional[int] = None


class AddQuestionsRequest(BaseModel):
    question_ids: List[int]
    question_points: Dict[int, int] = {}


class UpdateQuestionPointsRequest(BaseModel):
    question_points: Dict[int, int]


class GradingScoreRequest(BaseModel):
    student_id: int
    scores: List[Dict[str, float]]


class AIGradingRequest(BaseModel):
    question_id: int
    question_type: str
    question: str
    student_answer: str
    reference_answer: str
    scoring_points: Optional[List[str]] = None
    test_cases: Optional[List[Dict[str, Any]]] = None


class HandleAppealRequest(BaseModel):
    approved: bool
    reason: str


# ==================== 认证相关 ====================
@router.post("/login")
async def teacher_login(request: LoginRequest, session: AsyncSession = Depends(get_session)):
    """教师登录"""
    service = TeacherService(session)
    result = await service.login(request.username, request.password)
    if result:
        return result
    raise HTTPException(status_code=401, detail="用户名或密码错误")


@router.post("/logout")
async def teacher_logout():
    """教师登出"""
    return {"code": 200, "message": "登出成功", "data": None}


# ==================== 题库相关 ====================
@router.get("/question-banks/list")
async def get_question_banks(
    page: Optional[int] = 1, page_size: Optional[int] = 10,
    session: AsyncSession = Depends(get_session)
):
    """获取题库列表"""
    service = TeacherService(session)
    return await service.get_question_banks(page, page_size)


@router.post("/question-banks/create")
async def create_question_bank(
    request: QuestionBank, session: AsyncSession = Depends(get_session)
):
    """创建题库"""
    service = TeacherService(session)
    result = await service.create_question_bank(request.author_id, request.name, request.description)
    if isinstance(result, dict) and "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@router.delete("/question-banks/{bankId}")
async def delete_question_bank(bankId: int, session: AsyncSession = Depends(get_session)):
    """删除题库"""
    service = TeacherService(session)
    result = await service.delete_question_bank(bankId)
    if result:
        return result
    raise HTTPException(status_code=500, detail="删除题库失败")


@router.put("/question-banks/{bankId}")
async def update_question_bank(
    bankId: int, request: QuestionBank, session: AsyncSession = Depends(get_session)
):
    """更新题库"""
    service = TeacherService(session)
    result = await service.update_question_bank(bankId, request.author_id, request.name, request.description)
    if result:
        return result
    raise HTTPException(status_code=500, detail="更新题库失败")


# ==================== 题目相关 ====================
@router.post("/questions/create")
async def create_question(
    request: QuestionCreate, session: AsyncSession = Depends(get_session)
):
    """创建题目"""
    service = TeacherService(session)
    result = await service.create_question(
        request.bank_id, request.type, request.description,
        request.answer, request.options, request.analysis
    )
    if isinstance(result, dict) and "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@router.get("/question-banks/{bankId}/questions")
async def list_questions(bankId: int, session: AsyncSession = Depends(get_session)):
    """获取题库中的所有题目"""
    service = TeacherService(session)
    return await service.get_questions_by_bank(bankId)


@router.put("/questions/{questionId}")
async def update_question(
    questionId: int, request: QuestionUpdate, session: AsyncSession = Depends(get_session)
):
    """更新题目信息"""
    service = TeacherService(session)
    result = await service.update_question(
        questionId, request.type, request.description, request.answer,
        request.bank_id, request.options, request.analysis
    )
    if isinstance(result, dict) and "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    if not result:
        raise HTTPException(status_code=404, detail="题目不存在")
    return result


@router.delete("/questions/{questionId}")
async def delete_question(questionId: int, session: AsyncSession = Depends(get_session)):
    """删除题目"""
    service = TeacherService(session)
    result = await service.delete_question(questionId)
    if not result:
        raise HTTPException(status_code=404, detail="题目不存在")
    return {"message": "删除成功"}


# ==================== 学生成绩相关 ====================
@router.get("/student-grades")
async def get_student_grades(
    class_name: Optional[str] = None, exam_name: Optional[str] = None,
    semester: Optional[str] = None, sort_by: Optional[str] = "score_desc",
    page: Optional[int] = 1, page_size: Optional[int] = 10,
    session: AsyncSession = Depends(get_session)
):
    """获取学生成绩列表（教师端）"""
    service = TeacherService(session)
    return await service.get_student_grades(class_name, exam_name, semester, sort_by, page, page_size)


@router.get("/student-grades/class-exams")
async def get_class_exams(class_name: str, session: AsyncSession = Depends(get_session)):
    """获取班级考试列表"""
    service = TeacherService(session)
    return await service.get_class_exams(class_name)


@router.get("/student-grades/statistics")
async def get_grades_statistics(
    class_name: Optional[str] = None, exam_name: Optional[str] = None,
    semester: Optional[str] = None, session: AsyncSession = Depends(get_session)
):
    """获取成绩统计数据"""
    service = TeacherService(session)
    return await service.get_grades_statistics(class_name, exam_name, semester)


# ==================== 考试相关 ====================
@router.post("/exams/create")
async def create_exam(request: ExamCreate, session: AsyncSession = Depends(get_session)):
    """创建考试"""
    service = TeacherService(session)
    result = await service.create_exam(request.model_dump())
    return result


@router.get("/exams")
async def get_exams_list(
    teacher_id: Optional[int] = None, status: Optional[str] = None,
    page: Optional[int] = 1, page_size: Optional[int] = 10,
    session: AsyncSession = Depends(get_session)
):
    """获取考试列表（教师端）"""
    service = TeacherService(session)
    result = await service.get_exams(teacher_id, status, page, page_size)
    return result


@router.get("/exams/detail/{exam_id}")
async def get_exam_detail(exam_id: int, session: AsyncSession = Depends(get_session)):
    """获取考试详情（包含题目列表）"""
    service = TeacherService(session)
    result = await service.get_exam_detail(exam_id)
    if not result:
        raise HTTPException(status_code=404, detail="考试不存在")
    return result


@router.post("/exams/{exam_id}/questions")
async def add_questions_to_exam(
    exam_id: int, request: AddQuestionsRequest, session: AsyncSession = Depends(get_session)
):
    """添加题目到考试"""
    service = TeacherService(session)
    result = await service.add_questions_to_exam(exam_id, request.question_ids, request.question_points)
    if isinstance(result, dict) and "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@router.delete("/exams/{exam_id}/questions/{question_id}")
async def remove_question_from_exam(
    exam_id: int, question_id: int, session: AsyncSession = Depends(get_session)
):
    """从考试中删除题目"""
    service = TeacherService(session)
    return await service.remove_question_from_exam(exam_id, question_id)


@router.put("/exams/{exam_id}/questions/points")
async def update_question_points(
    exam_id: int, request: UpdateQuestionPointsRequest, session: AsyncSession = Depends(get_session)
):
    """批量更新考试中题目的分值"""
    service = TeacherService(session)
    return await service.update_question_points(exam_id, request.question_points)


@router.put("/exams/{exam_id}")
async def update_exam(
    exam_id: int, request: ExamCreate, session: AsyncSession = Depends(get_session)
):
    """更新考试基本信息"""
    service = TeacherService(session)
    result = await service.update_exam(exam_id, request.model_dump())
    if not result:
        raise HTTPException(status_code=404, detail="考试不存在")
    return result


@router.put("/exams/{exam_id}/publish")
async def publish_exam(exam_id: int, session: AsyncSession = Depends(get_session)):
    """发布考试"""
    service = TeacherService(session)
    result = await service.publish_exam(exam_id)
    if isinstance(result, dict) and "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@router.delete("/exams/{exam_id}")
async def delete_exam(exam_id: int, session: AsyncSession = Depends(get_session)):
    """删除考试"""
    service = TeacherService(session)
    result = await service.delete_exam(exam_id)
    if isinstance(result, dict) and "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    return {"message": "删除成功"}


# ==================== 数据统计相关 ====================
@router.get("/dashboard/stats")
async def get_dashboard_stats(session: AsyncSession = Depends(get_session)):
    """获取教师控制台统计数据"""
    service = TeacherService(session)
    return await service.get_dashboard_stats()


@router.get("/analytics/exams")
async def get_finished_exams(
    class_name: Optional[str] = None, semester: Optional[str] = None,
    session: AsyncSession = Depends(get_session)
):
    """获取已完成的考试列表"""
    service = TeacherService(session)
    return await service.get_finished_exams(class_name, semester)


@router.get("/analytics")
async def get_analytics(
    exam_id: Optional[int] = None, class_name: Optional[str] = None,
    semester: Optional[str] = None, session: AsyncSession = Depends(get_session)
):
    """获取数据统计分析"""
    service = TeacherService(session)
    return await service.get_analytics(exam_id, class_name, semester)


# ==================== 阅卷相关 ====================
@router.get("/exams/{exam_id}/grading")
async def get_grading_list(
    exam_id: int, status: Optional[str] = None, session: AsyncSession = Depends(get_session)
):
    """获取待阅卷的学生答卷列表"""
    service = TeacherService(session)
    result = await service.get_grading_list(exam_id, status)
    if isinstance(result, dict) and "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    return result


@router.get("/exams/{exam_id}/grading/{student_id}")
async def get_student_paper(
    exam_id: int, student_id: int, session: AsyncSession = Depends(get_session)
):
    """获取学生答卷详情（含题目和答案）"""
    service = TeacherService(session)
    result = await service.get_student_paper(exam_id, student_id)
    if not result:
        raise HTTPException(status_code=404, detail="学生答卷不存在")
    return result


@router.put("/exams/{exam_id}/grading")
async def submit_grading_scores(
    exam_id: int, request: GradingScoreRequest, session: AsyncSession = Depends(get_session)
):
    """提交阅卷评分"""
    service = TeacherService(session)
    result = await service.submit_grading_scores(exam_id, request.student_id, request.scores)
    if isinstance(result, dict) and "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


# ==================== AI阅卷相关 ====================
@router.post("/ai-grade")
async def ai_grade_question(request: AIGradingRequest, session: AsyncSession = Depends(get_session)):
    """使用AI对主观题进行评分"""
    service = TeacherService(session)
    return service.ai_grade_question(
        request.question_id, request.question_type, request.question,
        request.student_answer, request.reference_answer,
        request.scoring_points, request.test_cases,
    )


@router.post("/ai-grade/batch")
async def ai_grade_questions_batch(requests: List[AIGradingRequest], session: AsyncSession = Depends(get_session)):
    """批量使用AI对主观题进行评分"""
    service = TeacherService(session)
    return service.ai_grade_batch([r.model_dump() for r in requests])


# ==================== 作弊监测相关 ====================
@router.get("/cheating-records")
async def get_cheating_records(
    page: int = 1, page_size: int = 10, exam_id: Optional[str] = None,
    session: AsyncSession = Depends(get_session),
):
    """获取作弊记录列表（教师端，分页）"""
    service = TeacherService(session)
    return await service.get_cheating_records(page, page_size, exam_id)


@router.delete("/cheating-records/{record_id}")
async def delete_cheating_record(record_id: int, session: AsyncSession = Depends(get_session)):
    """删除作弊记录"""
    service = TeacherService(session)
    return await service.delete_cheating_record(record_id)


@router.post("/cheating-records/{record_id}/appeal")
async def handle_appeal(
    record_id: int, request: HandleAppealRequest, session: AsyncSession = Depends(get_session)
):
    """教师处理学生申诉"""
    service = TeacherService(session)
    result = await service.handle_appeal(record_id, request.approved, request.reason)
    if isinstance(result, dict) and "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result
