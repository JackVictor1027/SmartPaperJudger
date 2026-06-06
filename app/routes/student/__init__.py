from .student import router as student_router
from .feedback import router as feedback_router
from .tutor import router as tutor_router

__all__ = ["student_router", "feedback_router", "tutor_router"]