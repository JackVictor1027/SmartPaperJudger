"""
学生端 API 路由模块

职责：接收前端请求，调用 services 层处理业务逻辑，返回响应
"""
from fastapi import APIRouter, HTTPException, Depends, Header
from pydantic import BaseModel
from typing import Literal, Optional, List
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_session
from database.dao import StudentQuery
from app.services.student_service import StudentService

import logging
logger = logging.getLogger(__name__)
router = APIRouter(prefix="/student", tags=["student"])


# ==================== 工具函数 ====================
def parse_token(authorization: Optional[str]) -> Optional[int]:
    """从 Authorization header 解析学生 ID"""
    if not authorization or not authorization.startswith("Bearer "):
        return None
    token = authorization[7:]
    if token.startswith("student_token_"):
        try:
            return int(token.split("_")[-1])
        except (ValueError, IndexError):
            return None
    return None


async def get_current_student(
    authorization: Optional[str] = Header(None),
    session: AsyncSession = Depends(get_session)
) -> dict:
    """从 token 获取当前登录学生信息（依赖注入）"""
    student_id = parse_token(authorization)
    if not student_id:
        raise HTTPException(status_code=401, detail="未登录或 token 格式错误")
    student_query = StudentQuery(session)
    student = await student_query.find_by_id(student_id)
    if not student:
        raise HTTPException(status_code=401, detail="学生不存在")
    return student


# ==================== 请求体模型 ====================
class LoginRequest(BaseModel):
    username: str
    password: str
    role: Literal["teacher", "student"]


class SubmitExamRequest(BaseModel):
    answers: List[dict]


class SubmitAppealRequest(BaseModel):
    reason: str


# ==================== 认证相关 ====================
@router.post("/login")
async def student_login(request: LoginRequest, session: AsyncSession = Depends(get_session)):
    """学生登录"""
    service = StudentService(session)
    result = await service.login(request.username, request.password)
    if result:
        return result
    raise HTTPException(status_code=401, detail="用户名或密码错误")


@router.post("/logout")
async def student_logout():
    """学生登出"""
    return {"code": 200, "message": "登出成功", "data": None}


# ==================== 考试相关 ====================
@router.get("/exams")
async def get_exams(
    current_student: dict = Depends(get_current_student),
    session: AsyncSession = Depends(get_session)
):
    """获取学生可参加的考试列表"""
    service = StudentService(session)
    result = await service.get_exams(current_student["id"])
    if result is None:
        raise HTTPException(status_code=400, detail="学生未分配班级")
    return result


@router.get("/exams/{exam_id}")
async def get_exam_detail(
    exam_id: int,
    current_student: dict = Depends(get_current_student),
    session: AsyncSession = Depends(get_session)
):
    """获取考试详情（考试进行中返回题目）"""
    service = StudentService(session)
    result = await service.get_exam_detail(current_student["id"], exam_id)
    if result is None:
        raise HTTPException(status_code=404, detail="考试不存在或无权访问")
    return result


@router.post("/exams/{exam_id}/start")
async def start_exam(
    exam_id: int,
    current_student: dict = Depends(get_current_student),
    session: AsyncSession = Depends(get_session)
):
    """学生开始考试（验证）"""
    service = StudentService(session)
    result = await service.start_exam(current_student["id"], exam_id)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    logger.info(f"学生 [{current_student['name']}] 开始考试 [{result.get('exam_name')}]")
    return result


@router.post("/exams/{exam_id}/submit")
async def submit_exam(
    exam_id: int,
    request: SubmitExamRequest,
    current_student: dict = Depends(get_current_student),
    session: AsyncSession = Depends(get_session)
):
    """提交考试答案"""
    service = StudentService(session)
    result = await service.submit_exam(current_student["id"], exam_id, request.answers)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    logger.info(f"学生 [{current_student['name']}] 提交考试 [{result.get('exam_name')}]，得分: {result.get('total_score')}")
    return result


@router.get("/exams/{exam_id}/review")
async def get_exam_result(
    exam_id: int,
    current_student: dict = Depends(get_current_student),
    session: AsyncSession = Depends(get_session)
):
    """获取考试结果回顾"""
    service = StudentService(session)
    result = await service.get_exam_review(current_student["id"], exam_id)
    if "error" in result:
        status = 400 if "尚未阅卷" in result["error"] else 404
        raise HTTPException(status_code=status, detail=result["error"])
    return result


@router.get("/records")
async def get_exam_records(
    current_student: dict = Depends(get_current_student),
    session: AsyncSession = Depends(get_session)
):
    """获取学生的考试记录列表"""
    service = StudentService(session)
    return await service.get_exam_records(current_student["id"])


# ==================== 作弊记录与申诉 ====================
@router.get("/cheats")
async def get_student_cheating_records(
    student: dict = Depends(get_current_student),
    session: AsyncSession = Depends(get_session),
):
    """获取当前学生的作弊记录"""
    service = StudentService(session)
    result = await service.get_cheating_records(student["id"])
    if result is None:
        raise HTTPException(status_code=401, detail="学生不存在或缺少学号")
    return {"data": result}


@router.post("/cheats/{record_id}/appeal")
async def submit_appeal(
    record_id: int,
    request: SubmitAppealRequest,
    student: dict = Depends(get_current_student),
    session: AsyncSession = Depends(get_session),
):
    """学生对作弊记录提交申诉"""
    service = StudentService(session)
    result = await service.submit_appeal(
        student["id"], str(student["sid"]), record_id, request.reason
    )
    if "error" in result:
        status = 400 if "已经提交过" in result["error"] else 404
        raise HTTPException(status_code=status, detail=result["error"])
    return result


@router.post("/behavior-event")
async def report_behavior_event(
    event_data: dict,
    student: dict = Depends(get_current_student),
    session: AsyncSession = Depends(get_session),
):
    """接收前端上报的考生行为事件"""
    service = StudentService(session)
    result = await service.report_behavior_event(
        student["id"], str(student["sid"]), event_data
    )
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result
