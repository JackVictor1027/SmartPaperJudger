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

class QuestionCreate(BaseModel):
    bank_id: int
    type: str
    content: str
    options: list[str]
    correct_answer: str
    analysis: Optional[str] = None

class QuestionUpdate(BaseModel):
    description: str
    bank_id: int
    type: str
    answer: dict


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

# 删除题库
@app.delete("/teacher/question-banks/{bankId}")
async def delete_question_bank(
    bankId:int,
    session: AsyncSession = Depends(get_session)
):
    teacher_delete = TeacherCreate(session)
    q_bank = await teacher_delete.delete_question_bank(bankId)

    if q_bank:
        return q_bank
    raise HTTPException(status_code=500,detail="删除题库失败")

@app.put("/teacher/question-banks/{bankId}")
async def update_question_bank(
        bankId: int,
        request: QuestionBank,
        session: AsyncSession = Depends(get_session)
):
    """教师 更新题库"""
    teacher_update = TeacherCreate(session)
    q_bank = await teacher_update.update_question_bank(bankId, request)
    if q_bank:
        return q_bank
    raise HTTPException(status_code=500, detail="更新题库失败")

@app.post("/teacher/questions/create")
async def create_question(
        request: QuestionCreate,
        session: AsyncSession = Depends(get_session)
):
    """教师创建题目"""
    import json
    import uuid
    from sqlalchemy import text

    # 生成唯一的题目编号
    pid = f"Q_{uuid.uuid4().hex[:12].upper()}"

    # 将选项和答案序列化为JSON
    answer_data = {
        "options": request.options,
        "correct_answer": request.correct_answer,
        "analysis": request.analysis
    }
    answer_json = json.dumps(answer_data, ensure_ascii=False)

    # 插入题目
    insert_sql = """
        INSERT INTO question (pid, description, answer, type, bank_id)
        VALUES (:pid, :description, :answer, :type, :bank_id)
        RETURNING id, pid, description, answer, type, bank_id
    """

    result = await session.execute(
        text(insert_sql),
        {
            "pid": pid,
            "description": request.content,
            "answer": answer_json,
            "type": request.type,
            "bank_id": request.bank_id
        }
    )
    await session.commit()
    created_question = result.fetchone()

    return {
        "id": created_question.id,
        "bank_id": created_question.bank_id,
        "type": created_question.type,
        "content": created_question.description,
        "options": request.options,
        "correct_answer": request.correct_answer,
        "analysis": request.analysis
    }

@app.get("/teacher/question-banks/{bankId}/questions")
async def list_questions(
        bankId: int,
        session: AsyncSession = Depends(get_session)
):
    import json

    query_sql = """
        SELECT id, pid, description, answer, type, bank_id
        FROM question
        WHERE bank_id = :bank_id
        ORDER BY id ASC
    """
    result = await session.execute(text(query_sql), {"bank_id": bankId})
    rows = result.fetchall()

    questions = []
    for row in rows:
        # 解析 answer JSON 字段
        answer_data = json.loads(row.answer) if row.answer else {}

        questions.append({
            "id": row.id,
            "bank_id": row.bank_id,
            "type": row.type,
            "content": row.description,
            "options": answer_data.get("options", []),
            "correct_answer": answer_data.get("correct_answer", ""),
            "analysis": answer_data.get("analysis", "")
        })

    return questions

@app.put("/teacher/questions/{questionId}")
async def update_question(
        questionId: int,
        request: QuestionCreate,
        session: AsyncSession = Depends(get_session)
    ):
    """更新题目信息"""
    import json

    # 将选项和答案序列化为JSON
    answer_data = {
        "options": request.options,
        "correct_answer": request.correct_answer,
        "analysis": request.analysis
    }
    answer_json = json.dumps(answer_data, ensure_ascii=False)

    # 更新题目
    update_sql = """
        UPDATE question
        SET description = :description, answer = :answer, type = :type, bank_id = :bank_id
        WHERE id = :question_id
        RETURNING id, pid, description, answer, type, bank_id
    """

    result = await session.execute(
        text(update_sql),
        {
            "question_id": questionId,
            "description": request.content,
            "answer": answer_json,
            "type": request.type,
            "bank_id": request.bank_id
        }
    )
    await session.commit()
    updated_question = result.fetchone()

    if not updated_question:
        raise HTTPException(status_code=404, detail="题目不存在")

    return {
        "id": updated_question.id,
        "bank_id": updated_question.bank_id,
        "type": updated_question.type,
        "content": updated_question.description,
        "options": request.options,
        "correct_answer": request.correct_answer,
        "analysis": request.analysis
    }

@app.delete("/teacher/questions/{questionId}")
async def delete_question(
        questionId: int,
        session: AsyncSession = Depends(get_session)
    ):
    """删除题目"""
    teacher_query = TeacherCreate(session)
    result = await teacher_query.delete_question(questionId)

    if not result:
        raise HTTPException(status_code=404, detail="题目不存在")

    return {"message": "删除成功"}



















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