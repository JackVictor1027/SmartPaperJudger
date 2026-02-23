"""
考试状态管理后台进程

定期检查考试状态并根据时间自动更新状态转换：
- draft -> published: 教师手动发布
- published -> ongoing: 到达开始时间
- ongoing -> finished: 到达结束时间
- finished -> graded: 完成排名计算
"""
import asyncio
import logging
from datetime import datetime
from typing import Optional, List
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from database.pool import get_session

logger = logging.getLogger(__name__)


# 考试状态枚举
class ExamStatus:
    """考试状态常量"""
    DRAFT = "draft"           # 草稿
    PUBLISHED = "published"   # 已发布
    ONGOING = "ongoing"       # 进行中
    FINISHED = "finished"     # 已结束
    GRADED = "graded"         # 已阅卷


class ExamStatusProcess:
    """
    考试状态管理后台进程

    定期扫描数据库中的考试，根据当前时间和考试时间自动更新状态：
    1. draft 状态保持不变（教师编辑中）
    2. published 状态：当前时间 < start_time，保持 published
    3. published 状态：start_time <= 当前时间 < end_time，变为 ongoing
    4. published/ongoing 状态：当前时间 >= end_time，变为 finished
    """

    # 检查间隔（秒）
    CHECK_INTERVAL = 30

    def __init__(self, check_interval: int = None):
        """
        初始化状态处理器

        Args:
            check_interval: 检查间隔（秒），默认使用类属性 CHECK_INTERVAL
        """
        self.check_interval = check_interval or self.CHECK_INTERVAL
        self._running = False
        self._task: Optional[asyncio.Task] = None
        self.logger = logger

    async def _get_session(self) -> AsyncSession:
        """获取数据库会话"""
        async for session in get_session():
            yield session
            break

    async def _process_exam_status(self, session: AsyncSession):
        """
        处理所有考试的状态更新

        Args:
            session: 数据库会话
        """
        now = datetime.now()

        # 1. 将 published 状态且到达开始时间的考试更新为 ongoing
        update_ongoing_sql = """
            UPDATE exam
            SET status = :ongoing
            WHERE id IN (
                SELECT id FROM exam
                WHERE status = :published
                  AND start_time <= :now
                  AND (end_time IS NULL OR end_time > :now)
            )
            RETURNING id, exam_id, exam_name
        """

        result = await session.execute(
            text(update_ongoing_sql),
            {
                "published": ExamStatus.PUBLISHED,
                "ongoing": ExamStatus.ONGOING,
                "now": now
            }
        )

        ongoing_exams = result.fetchall()
        if ongoing_exams:
            for row in ongoing_exams:
                self.logger.info(f"考试 [{row.exam_name}] (ID: {row.id}) 状态已更新为: 进行中")

        # 2. 将 published/ongoing 状态且已过结束时间的考试更新为 finished
        update_finished_sql = """
            UPDATE exam
            SET status = :finished
            WHERE id IN (
                SELECT id FROM exam
                WHERE status IN (:published, :ongoing)
                  AND end_time IS NOT NULL
                  AND end_time <= :now
            )
            RETURNING id, exam_id, exam_name
        """

        result = await session.execute(
            text(update_finished_sql),
            {
                "published": ExamStatus.PUBLISHED,
                "ongoing": ExamStatus.ONGOING,
                "finished": ExamStatus.FINISHED,
                "now": now
            }
        )

        finished_exams = result.fetchall()
        if finished_exams:
            # 对刚结束的考试进行排名计算
            for row in finished_exams:
                self.logger.info(f"考试 [{row.exam_name}] (ID: {row.id}) 状态已更新为: 已结束")
                # 触发排名计算
                try:
                    await self._calculate_exam_ranks(session, row.exam_id, row.exam_name)
                except Exception as e:
                    self.logger.error(f"计算考试 [{row.exam_name}] 排名时出错: {e}")

        await session.commit()

    async def _calculate_exam_ranks(self, session: AsyncSession, exam_id: str, exam_name: str):
        """
        计算考试的班级排名

        Args:
            session: 数据库会话
            exam_id: 考试ID (exam.exam_id)
            exam_name: 考试名称
        """
        # 获取该考试所有学生的成绩，按分数降序排列
        scores_sql = """
            SELECT student_id, total_score
            FROM exam_score_summary
            WHERE exam_id = :exam_id
            ORDER BY total_score DESC
        """

        result = await session.execute(text(scores_sql), {"exam_id": exam_id})
        scores = result.fetchall()

        if not scores:
            self.logger.info(f"考试 [{exam_name}] 没有学生成绩，跳过排名计算")
            return

        # 计算排名并更新
        rank = 1
        prev_score = None
        same_rank_count = 0

        for i, row in enumerate(scores):
            student_id = row.student_id
            total_score = row.total_score

            # 处理同分情况
            if prev_score is not None and total_score == prev_score:
                same_rank_count += 1
            else:
                rank = i + 1
                same_rank_count = 0
                prev_score = total_score

            # 更新排名
            update_rank_sql = """
                UPDATE exam_score_summary
                SET rank_in_class = :rank
                WHERE exam_id = :exam_id AND student_id = :student_id
            """
            await session.execute(
                text(update_rank_sql),
                {"exam_id": exam_id, "student_id": student_id, "rank": rank}
            )

        self.logger.info(f"考试 [{exam_name}] 排名计算完成，共 {len(scores)} 名学生")

    async def _run_loop(self):
        """后台任务主循环"""
        self.logger.info(f"考试状态管理后台进程已启动，检查间隔: {self.check_interval} 秒")

        while self._running:
            try:
                async for session in get_session():
                    try:
                        await self._process_exam_status(session)
                        break
                    except Exception as e:
                        self.logger.error(f"处理考试状态时出错: {e}")
                        await session.rollback()
                        break
            except Exception as e:
                self.logger.error(f"获取数据库会话时出错: {e}")

            # 等待下一次检查
            await asyncio.sleep(self.check_interval)

        self.logger.info("考试状态管理后台进程已停止")

    def start(self):
        """启动后台任务"""
        if self._running:
            self.logger.warning("考试状态管理后台进程已在运行中")
            return

        self._running = True
        self._task = asyncio.create_task(self._run_loop())
        self.logger.info("考试状态管理后台进程启动命令已执行")

    async def stop(self):
        """停止后台任务"""
        if not self._running:
            return

        self.logger.info("正在停止考试状态管理后台进程...")
        self._running = False

        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None

        self.logger.info("考试状态管理后台进程已停止")

    @property
    def is_running(self) -> bool:
        """检查后台任务是否正在运行"""
        return self._running


# 全局状态处理器实例
_status_processor: Optional[ExamStatusProcess] = None


def start_status_processor(check_interval: int = None) -> ExamStatusProcess:
    """
    启动全局考试状态处理器

    Args:
        check_interval: 检查间隔（秒）

    Returns:
        ExamStatusProcess 实例
    """
    global _status_processor

    if _status_processor is None:
        _status_processor = ExamStatusProcess(check_interval=check_interval)
        _status_processor.start()
    elif not _status_processor.is_running:
        _status_processor.start()

    return _status_processor


async def stop_status_processor():
    """停止全局考试状态处理器"""
    global _status_processor

    if _status_processor:
        await _status_processor.stop()
        _status_processor = None