from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import logging

from database import init_db, close_db
from app.services import start_status_processor, stop_status_processor
from app.services.cheating_monitor import init_cheating_monitor
from app.routes.student import student_router, feedback_router, tutor_router
from app.routes.teacher import teacher_router

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    init_db(echo=False)

    # 启动考试状态管理后台进程
    start_status_processor(check_interval=30)

    # 初始化作弊监测服务
    init_cheating_monitor()

    logger.info("Application started")

    yield

    # 停止考试状态管理后台进程
    await stop_status_processor()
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

# 注册路由
app.include_router(student_router)
app.include_router(teacher_router)
app.include_router(feedback_router)
app.include_router(tutor_router)