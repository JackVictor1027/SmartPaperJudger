from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Literal, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text, func
from contextlib import asynccontextmanager
import logging

from database import init_db, close_db, get_session
from database.queries import TeacherQuery, StudentQuery
from database.queries.teacher import TeacherCreate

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

class QuestionBank(BaseModel):
    author_id: int
    name: str
    description: str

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

@app.get("/teacher/question-banks/list")
async def get_question_banks(
    page: Optional[int] = 1,
    page_size: Optional[int] = 10,
    session: AsyncSession = Depends(get_session)
):
    """获取题库列表"""
    # 计算 offset 和 limit
    offset = (page - 1) * page_size

    # 查询题库列表（带教师姓名和题目数量）
    list_sql = """
        SELECT qb.id, qb.name, qb.description, qb.author_id,
               t.name as author, qb.update_time as updated_at,
               (SELECT COUNT(*) FROM question q WHERE q.bank_id = qb.id) as question_count
        FROM question_bank qb
        LEFT JOIN teacher t ON qb.author_id = t.id
        ORDER BY qb.update_time DESC
        LIMIT :limit OFFSET :offset
    """

    # 查询总数
    count_sql = "SELECT COUNT(*) as total FROM question_bank"

    # 执行查询
    result = await session.execute(text(list_sql), {"limit": page_size, "offset": offset})
    items = [dict(row._mapping) for row in result.fetchall()]

    count_result = await session.execute(text(count_sql))
    total = count_result.scalar() or 0

    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size
    }

@app.post("/teacher/question-banks/create")
async def create_question_bank(
        request: QuestionBank,
        session: AsyncSession = Depends(get_session)
):
    """教师 创建题库"""
    from sqlalchemy import text

    # 检查是否已存在同名题库
    check_sql = "SELECT id FROM question_bank WHERE name = :name AND author_id = :author_id"
    result = await session.execute(text(check_sql), {"name": request.name, "author_id": request.author_id})
    existing = result.fetchone()

    if existing is not None:
        raise HTTPException(status_code=400, detail="题库名称已存在")

    teacher_create = TeacherCreate(session)
    q_bank = await teacher_create.create_question_bank(request)

    if q_bank:
        return q_bank
    raise HTTPException(status_code=500, detail="创建题库失败")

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