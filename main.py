from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Literal

app = FastAPI()

# 添加 CORS 中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],  # Vue3 默认开发端口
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
async def teacher_login(request: LoginRequest):
    # TODO: 实际项目中应该验证密码和从数据库查询用户信息
    if request.username == "teacher" and request.password == "123456":
        return {
            "access_token": "mock_token_" + request.username,
            "token_type": "bearer",
            "user": {
                "id": 1,
                "username": request.username,
                "name": "教师用户",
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
async def student_login(request: LoginRequest):
    # TODO: 实际项目中应该验证密码和从数据库查询用户信息
    if request.username == "student" and request.password == "123456":
        return {
            "access_token": "mock_token_" + request.username,
            "token_type": "bearer",
            "user": {
                "id": 2,
                "username": request.username,
                "name": "学生用户",
                "role": "student"
            }
        }
    raise HTTPException(status_code=401, detail="用户名或密码错误")