"""
学生端 AI 助教代理路由

前端不直接暴露 API Key，通过此后端代理转发请求到阿里云通义千问 API。
"""
import os
import httpx
from fastapi import APIRouter, HTTPException, Depends

from .student import get_current_student

router = APIRouter(prefix="/student/tutor", tags=["student-tutor"])

DASHSCOPE_API_KEY = os.getenv("DASHSCOPE_API_KEY", "")
DASHSCOPE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions"
SYSTEM_PROMPT = (
    "你是一位专业的学习助教，擅长帮助学生解答学习中遇到的各种问题。"
    "请用简洁、友好的语言回答问题，并在适当的时候提供详细的解释。"
)


@router.post("/chat")
async def tutor_chat(
    body: dict,
    current_student: dict = Depends(get_current_student),
):
    """AI 助教对话代理，转发请求到通义千问 API"""
    if not DASHSCOPE_API_KEY:
        raise HTTPException(status_code=500, detail="AI API Key 未配置")

    messages = body.get("messages", [])
    if not messages:
        raise HTTPException(status_code=400, detail="消息不能为空")

    # 构建请求
    payload = {
        "model": "qwen3.5-flash",
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            *messages,
        ],
    }

    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                DASHSCOPE_URL,
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {DASHSCOPE_API_KEY}",
                },
                json=payload,
            )

        if response.status_code != 200:
            raise HTTPException(
                status_code=502,
                detail=f"AI API 请求失败: {response.status_code}",
            )

        data = response.json()
        ai_content = (
            data.get("choices", [{}])[0].get("message", {}).get("content", "")
            or "抱歉，我暂时无法回答这个问题。"
        )

        return {
            "code": 200,
            "data": {
                "role": "assistant",
                "content": ai_content,
            },
        }

    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="AI API 请求超时")
    except httpx.RequestError:
        raise HTTPException(status_code=502, detail="AI API 网络请求失败")