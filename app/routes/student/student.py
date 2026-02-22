from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Literal, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
import logging

from database import get_session
from database.queries import StudentQuery

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/student", tags=["student"])


# 请求体模型
class LoginRequest(BaseModel):
    username: str
    password: str
    role: Literal["teacher", "student"]


@router.post("/login")
async def student_login(
    request: LoginRequest,
    session: AsyncSession = Depends(get_session)
):
    """学生登录"""
    student_query = StudentQuery(session)
    student = await student_query.find_by_sid(request.username)

    if student and await student_query.verify_password(student["id"], request.password):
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
    raise HTTPException(status_code=401, detail="用户名或密码错误")


@router.post("/logout")
async def student_logout():
    """学生登出"""
    logger.info("学生登出")
    return {
        "code": 200,
        "message": "登出成功",
        "data": None
    }

@router.get("/exams")
async def get_exams(
    session: AsyncSession = Depends(get_session)
):
