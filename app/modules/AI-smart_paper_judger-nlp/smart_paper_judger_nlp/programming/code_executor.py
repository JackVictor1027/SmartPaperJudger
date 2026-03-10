"""
代码执行器（子进程沙箱）

使用“独立子进程 + 资源限制”执行学生代码，在不侵入学生代码本身的前提下，
一定程度上隔离危险操作，并限制运行时间和内存占用。
"""

import json
import subprocess
import sys
import traceback
from dataclasses import dataclass
from typing import Any, List

from smart_paper_judger_nlp.core.schemas import TestCase


@dataclass
class ExecResult:
    """代码执行结果"""

    success: bool  # 是否执行成功
    outputs: List[Any]  # 测试用例的输出结果
    error_type: str | None = None  # 错误类型
    error_message: str = ""  # 错误消息
    error_line: int | None = None  # 错误行号


class CodeExecutor:
    """
    代码执行器（子进程沙箱）

    在独立子进程中执行学生代码，并对执行时间和资源占用施加限制。
    """

    def __init__(self, timeout_seconds: int = 2, memory_limit_mb: int = 256):
        """
        Args:
            timeout_seconds: 单次评分中子进程的最大运行时间（秒）
            memory_limit_mb: 子进程内存上限（仅在类 Unix 系统上生效）
        """
        self.timeout_seconds = timeout_seconds
        self.memory_limit_mb = memory_limit_mb

    def execute(self, code: str, test_cases: List[TestCase]) -> ExecResult:
        """
        在子进程沙箱中执行代码并返回结果。

        Args:
            code: 学生提交的 Python 代码
            test_cases: 测试用例列表
        """
        runner_source = self._build_runner_source(code, test_cases)

        try:
            proc = subprocess.run(
                [sys.executable, "-u", "-"],
                input=runner_source.encode("utf-8"),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=self.timeout_seconds,
            )
        except subprocess.TimeoutExpired:
            return ExecResult(
                success=False,
                outputs=[],
                error_type="Timeout",
                error_message=f"代码执行超时（超过 {self.timeout_seconds} 秒）",
                error_line=None,
            )
        except Exception as e:
            return ExecResult(
                success=False,
                outputs=[],
                error_type=type(e).__name__,
                error_message=str(e),
                error_line=None,
            )

        if proc.returncode != 0 and not proc.stdout:
            # 子进程异常退出且没有按约定输出 JSON
            return ExecResult(
                success=False,
                outputs=[],
                error_type="SubprocessError",
                error_message=proc.stderr.decode("utf-8", errors="ignore"),
                error_line=None,
            )

        try:
            payload = json.loads(
                proc.stdout.decode("utf-8", errors="ignore") or "{}"
            )
        except json.JSONDecodeError as e:
            return ExecResult(
                success=False,
                outputs=[],
                error_type="ProtocolError",
                error_message=f"子进程输出无法解析为JSON: {e}",
                error_line=None,
            )

        if payload.get("success"):
            return ExecResult(
                success=True,
                outputs=payload.get("outputs", []),
            )

        return ExecResult(
            success=False,
            outputs=[],
            error_type=payload.get("error_type") or "ExecutionError",
            error_message=payload.get("error_message", ""),
            error_line=payload.get("error_line"),
        )

    def _build_runner_source(
        self, code: str, test_cases: List[TestCase]
    ) -> str:
        """
        构造在子进程中执行的“运行器”脚本源码。

        该脚本会：
        1. 在类 Unix 系统上设置 CPU/内存资源限制；
        2. exec 学生代码到独立命名空间；
        3. 查找目标函数（优先 solution，其次第一个非下划线函数）；
        4. 依次执行测试用例并收集输出；
        5. 以 JSON 形式打印执行结果。
        """
        code_json = json.dumps(code)
        test_cases_json = json.dumps(
            [tc.model_dump() for tc in test_cases], ensure_ascii=False
        )

        runner = f"""
import json
import sys
import traceback

# 尝试在类 Unix 系统上设置资源限制；在 Windows 上忽略
try:
    import resource
    try:
        # 限制 CPU 时间（软、硬上限相同）
        resource.setrlimit(resource.RLIMIT_CPU, ({self.timeout_seconds}, {self.timeout_seconds}))
    except Exception:
        pass
    try:
        # 限制虚拟内存（单位：字节）
        mem_bytes = {self.memory_limit_mb} * 1024 * 1024
        resource.setrlimit(resource.RLIMIT_AS, (mem_bytes, mem_bytes))
    except Exception:
        pass
except Exception:
    resource = None

student_code = json.loads({code_json!r})
test_cases = json.loads({test_cases_json!r})

ns = {{}}
result = {{}}

try:
    exec(student_code, ns, ns)

    func = ns.get("solution")
    if not callable(func):
        for name, value in ns.items():
            if callable(value) and not name.startswith("_"):
                func = value
                break

    if not callable(func):
        raise ValueError("未找到可执行的函数")

    outputs = []
    for tc in test_cases:
        args = tc.get("input") or []
        value = func(*args)
        # 确保输出可被 JSON 序列化；若否则退化为字符串表示
        try:
            json.dumps(value)
            outputs.append(value)
        except TypeError:
            outputs.append(repr(value))

    result = {{"success": True, "outputs": outputs}}
except Exception as e:
    tb = e.__traceback__
    line_no = None
    while tb is not None:
        line_no = tb.tb_lineno
        tb = tb.tb_next
    result = {{
        "success": False,
        "error_type": type(e).__name__,
        "error_message": str(e),
        "error_line": line_no,
    }}

print(json.dumps(result, ensure_ascii=False))
"""
        return runner
