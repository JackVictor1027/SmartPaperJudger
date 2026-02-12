from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Literal
from sqlalchemy.ext.asyncio import AsyncSession
from contextlib import asynccontextmanager
import logging

from database import init_db, close_db, get_session
from database.queries import TeacherQuery, StudentQuery

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    init_db(echo=False)
    logger.info("Application started")
    yield
    await close_db()
    logger.info("Application shutdown")


app = FastAPI(title="SmartPaperJudger API", lifespan=lifespan)

# CORS 中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# 请求体模型
class LoginRequest(BaseModel):
    username: str
    password: str
    role: Literal["teacher", "student"]


@app.get("/")
async def root():
    return {"message": "Hello World"}


@app.get("/hello/{name}")
async def say_hello(name: str):
    return {"message": f"Hello {name}"}


@app.post("/teacher/login")
async def teacher_login(
    request: LoginRequest,
    session: AsyncSession = Depends(get_session)
):
    """教师登录"""
    teacher_query = TeacherQuery(session)
    teacher = await teacher_query.find_by_name(request.username)

    if teacher and await teacher_query.verify_password(teacher["id"], request.password):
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
    raise HTTPException(status_code=401, detail="用户名或密码错误")

@app.post("/teacher/logout")
async def teacher_logout():
    return {"message":"teacher logout!"}

@app.post("/student/logout")
async def teacher_logout():
    return {"message":"student logout!"}

@app.post("/student/login")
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