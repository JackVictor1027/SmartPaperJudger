"""
个性化学习反馈 API 路由模块

职责：接收前端请求，调用 services 层处理业务逻辑，返回响应
"""
from fastapi import APIRouter, HTTPException, Depends, Header
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional
import os
import logging

from database import get_session
from database.dao import FeedbackQuery, StudentQuery
from app.services.feedback_service import FeedbackService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/student/feedback", tags=["student-feedback"])


def _parse_student_token(authorization: Optional[str]) -> Optional[int]:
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


async def _get_current_student(
    authorization: Optional[str] = Header(None),
    session: AsyncSession = Depends(get_session)
) -> dict:
    """从 token 获取当前登录学生信息（依赖注入）"""
    student_id = _parse_student_token(authorization)
    if not student_id:
        raise HTTPException(status_code=401, detail="未登录或 token 格式错误")

    feedback_query = FeedbackQuery(session)
    student = await feedback_query.get_student_info(student_id)
    if not student:
        raise HTTPException(status_code=401, detail="学生不存在")
    student["id"] = student_id
    return student


@router.get("/records")
async def get_feedback_records(
    current_student: dict = Depends(_get_current_student),
    session: AsyncSession = Depends(get_session)
):
    """获取当前学生的反馈记录列表"""
    service = FeedbackService(session)
    records = await service.get_feedback_records(current_student["id"])
    return {"data": records}


@router.post("/{exam_id}/generate")
async def generate_feedback(
    exam_id: str,
    current_student: dict = Depends(_get_current_student),
    session: AsyncSession = Depends(get_session)
):
    """为指定考试生成个性化学习反馈"""
    service = FeedbackService(session)
    result = await service.generate_feedback(
        student_id=current_student["id"],
        student_sid=current_student["sid"],
        student_name=current_student["name"],
        class_name=current_student["class_name"],
        exam_id=exam_id,
    )
    if "error" in result:
        status = 500 if "PDF" in result["error"] or "保存" in result["error"] else 404
        raise HTTPException(status_code=status, detail=result["error"])
    return result


@router.get("/{exam_id}/pdf")
async def download_feedback_pdf(
    exam_id: str,
    current_student: dict = Depends(_get_current_student),
    session: AsyncSession = Depends(get_session)
):
    """下载指定考试的个性化学习反馈 PDF"""
    service = FeedbackService(session)
    result = await service.get_feedback_pdf(current_student["sid"], exam_id)
    if "error" in result:
        status = 404
        raise HTTPException(status_code=status, detail=result["error"])

    return FileResponse(
        path=result["pdf_path"],
        media_type="application/pdf",
        filename=f"学习反馈_{result['exam_name']}.pdf"
    )
