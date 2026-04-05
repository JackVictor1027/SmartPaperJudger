"""
数据库查询模块
提供各业务实体的数据访问接口
"""
from .teacher import TeacherQuery
from .student import StudentQuery
from .exam import ExamQuery
from .feedback import FeedbackQuery
from .cheating import CheatingQuery

__all__ = [
    "TeacherQuery",
    "StudentQuery",
    "ExamQuery",
    "FeedbackQuery",
    "CheatingQuery",
]