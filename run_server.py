"""
自定义启动脚本 - 解决 Windows 事件循环兼容性问题
"""
import asyncio
import selectors
import sys

# Windows 下使用 SelectorEventLoop
if sys.platform == "win32":
    asyncio.set_event_loop_policy(
        asyncio.WindowsSelectorEventLoopPolicy()
    )

import uvicorn

if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=False)