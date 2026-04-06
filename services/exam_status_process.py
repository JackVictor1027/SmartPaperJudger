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
from database.queries.student import StudentQuery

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
            # 对刚结束的考试进行处理
            for row in finished_exams:
                self.logger.info(f"考试 [{row.exam_name}] (ID: {row.id}) 状态已更新为: 已结束")
                try:
                    # 1. 收回所有未提交的答卷
                    await self._collect_unsubmitted_papers(session, row.id, row.exam_name)
                    # 2. 触发排名计算
                    await self._calculate_exam_ranks(session, row.exam_id, row.exam_name)
                    # 3. 触发静态作弊检测
                    await self._trigger_static_detection(row.id, row.exam_id, row.exam_name)
                except Exception as e:
                    self.logger.error(f"处理考试 [{row.exam_name}] 结束逻辑时出错: {e}")

        await session.commit()

    async def _collect_unsubmitted_papers(
        self, session: AsyncSession, exam_db_id: int, exam_name: str
    ):
        """
        收回考试结束时所有未提交的答卷

        当考试结束时，将所有状态为 'answering' 的答卷强制收回：
        1. 获取考试的所有题目
        2. 对每个未提交的学生，检查哪些题目已有答案记录
        3. 为没有答案记录的题目创建空记录（答案为空，分数为0）
        4. 更新答卷状态为 'waiting'（待阅卷）

        Args:
            session: 数据库会话
            exam_db_id: 考试的数据库ID (exam.id)
            exam_name: 考试名称
        """
        # 1. 获取考试的所有题目ID
        questions_sql = """
            SELECT ep.question_id, ep.point
            FROM exam_paper ep
            WHERE ep.exam_id = :exam_id
            ORDER BY ep.question_id
        """
        questions_result = await session.execute(
            text(questions_sql),
            {"exam_id": exam_db_id}
        )
        questions = questions_result.fetchall()

        if not questions:
            self.logger.warning(f"考试 [{exam_name}] 没有关联题目，跳过收卷")
            return

        question_ids = [q.question_id for q in questions]
        question_points = {q.question_id: q.point for q in questions}

        # 2. 查找所有未提交的答卷
        check_papers_sql = """
            SELECT sp.id as paper_id, sp.student_id, s.name as student_name
            FROM student_paper sp
            JOIN student s ON sp.student_id = s.id
            WHERE sp.exam_id = :exam_id AND sp.status = :answering
        """
        papers_result = await session.execute(
            text(check_papers_sql),
            {"exam_id": exam_db_id, "answering": "answering"}
        )
        unsubmitted_papers = papers_result.fetchall()

        if not unsubmitted_papers:
            self.logger.info(f"考试 [{exam_name}] 所有学生均已提交答卷")
            return

        # 3. 获取考试ID（字符串）
        exam_id_str_sql = """
            SELECT exam_id FROM exam WHERE id = :exam_id
        """
        exam_id_result = await session.execute(
            text(exam_id_str_sql),
            {"exam_id": exam_db_id}
        )
        exam_id_row = exam_id_result.fetchone()
        if not exam_id_row:
            self.logger.error(f"无法找到考试ID {exam_db_id} 的exam_id字符串")
            return
        exam_id_str = exam_id_row.exam_id

        # 4. 对每个未提交的学生进行强制收卷
        total_collected = 0
        for paper in unsubmitted_papers:
            student_id = paper.student_id
            student_name = paper.student_name

            # 检查该学生已有的答题记录
            existing_records_sql = """
                SELECT question_id
                FROM exam_record
                WHERE exam_id = :exam_id AND student_id = :student_id
            """
            existing_result = await session.execute(
                text(existing_records_sql),
                {"exam_id": exam_id_str, "student_id": student_id}
            )
            existing_question_ids = {r.question_id for r in existing_result.fetchall()}

            # 为没有答题记录的题目创建空记录（分数为0）
            missing_questions = set(question_ids) - existing_question_ids
            if missing_questions:
                for q_id in missing_questions:
                    insert_record_sql = """
                        INSERT INTO exam_record (exam_id, student_id, question_id, answer, score, submitted_at)
                        VALUES (:exam_id, :student_id, :question_id, :answer, :score, :submitted_at)
                    """
                    await session.execute(
                        text(insert_record_sql),
                        {
                            "exam_id": exam_id_str,
                            "student_id": student_id,
                            "question_id": q_id,
                            "answer": "",  # 空答案
                            "score": 0.0,  # 0分
                            "submitted_at": datetime.now()
                        }
                    )

            # 计算总分（已有记录的分数 + 新增记录的0分）
            total_score_sql = """
                SELECT COALESCE(SUM(score), 0) as total
                FROM exam_record
                WHERE exam_id = :exam_id AND student_id = :student_id
            """
            total_score_result = await session.execute(
                text(total_score_sql),
                {"exam_id": exam_id_str, "student_id": student_id}
            )
            total_score = total_score_result.fetchone().total or 0.0

            # 更新成绩汇总表
            upsert_score_sql = """
                INSERT INTO exam_score_summary (exam_id, student_id, total_score, exam_name)
                VALUES (:exam_id, :student_id, :total_score, :exam_name)
                ON CONFLICT (exam_id, student_id)
                DO UPDATE SET
                    total_score = EXCLUDED.total_score,
                    exam_name = COALESCE(EXCLUDED.exam_name, exam_score_summary.exam_name)
            """
            await session.execute(
                text(upsert_score_sql),
                {
                    "exam_id": exam_id_str,
                    "student_id": student_id,
                    "total_score": total_score,
                    "exam_name": exam_name
                }
            )

            # 更新答卷状态为 waiting
            update_status_sql = """
                UPDATE student_paper
                SET status = :waiting
                WHERE id = :paper_id
            """
            await session.execute(
                text(update_status_sql),
                {"waiting": "waiting", "paper_id": paper.paper_id}
            )

            total_collected += 1
            self.logger.info(
                f"  - 学生 [{student_name}] (ID: {student_id}) 的答卷已强制收回，"
                f"已作答 {len(existing_question_ids)}/{len(question_ids)} 题，总分: {total_score}"
            )

        await session.commit()
        self.logger.info(
            f"考试 [{exam_name}] 结束，已强制收回 {total_collected} 份未提交的答卷"
        )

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

    async def _trigger_static_detection(self, exam_db_id: int, exam_id_str: str, exam_name: str):
        """
        触发静态作弊检测
        在考试结束后执行静态作弊检测，分析主观题答案相似度。

        Args:
            exam_db_id: 考试的数据库ID (exam.id)
            exam_id_str: 考试编号 (exam.exam_id 字符串)
            exam_name: 考试名称
        """
        import importlib
        _static_detector_mod = importlib.import_module("app.modules.AI-cheating_monitor.static_detector")
        StaticCheatingDetector = _static_detector_mod.StaticCheatingDetector
        try:
            detector = StaticCheatingDetector()
            # 蟥询所有学生的主观题答题记录
            async for session in get_session():
                answers_sql = """
                    SELECT er.student_id, er.question_id, er.answer, q.type as question_type
                    FROM exam_record er
                    JOIN question q ON er.question_id = q.id
                    WHERE er.exam_id = :exam_id
                      AND q.type IN ('short_answer', 'code')
                      AND er.answer IS NOT NULL
                      AND er.answer != ''
                    ORDER BY er.question_id, er.student_id
                """
                result = await session.execute(text(answers_sql), {"exam_id": exam_id_str})
                rows = result.fetchall()
                if not rows:
                    self.logger.info(f"考试 [{exam_name}] 没有主观题答题记录，跳过静态检测")
                    return

                answers = [dict(row._mapping) for row in rows]
                detection_result = detector.detect(exam_id=exam_id_str, exam_name=exam_name, answers=answers)
                if not detection_result.detections:
                    self.logger.info(f"考试 [{exam_name}] 靣态检测未发现可疑行为")
                    return
                # cheating_record.student_id 为 VARCHAR（存学号 sid），exam_record 为整型 id，需先映射
                id_set = set()
                for sim in detection_result.detections:
                    id_set.add(sim.student_a_id)
                    id_set.add(sim.student_b_id)
                student_query = StudentQuery(session)
                sid_map = await student_query.get_sid_map_by_ids(list(id_set))
                # 写入数据库
                now = datetime.now()
                for sim in detection_result.detections:
                    for internal_id in [sim.student_a_id, sim.student_b_id]:
                        sid = sid_map.get(internal_id)
                        if not sid:
                            self.logger.warning(
                                "静态检测跳过写入作弊记录：找不到学号 sid，student.id=%s",
                                internal_id,
                            )
                            continue
                        insert_sql = """
                            INSERT INTO cheating_record
                                (exam_id, student_id, capture_time, description, punishment, report_url)
                            VALUES
                                (:exam_id, :student_id, :capture_time, :description, :punishment, :report_url)
                            ON CONFLICT DO NOTHING
                        """
                        await session.execute(text(insert_sql), {
                            "exam_id": exam_id_str,
                            "student_id": sid,
                            "capture_time": now,
                            "description": sim.details,
                            "punishment": detector.get_punishment(sim.risk_level),
                            "report_url": sim.details,
                        })
                await session.commit()
                self.logger.info(
                    f"考试 [{exam_name}] 静态检测完成, "
                    f"发现 {detection_result.total_flagged} 对可疑作答, "
                    f"已写入 {detection_result.total_flagged * 2} 条作弊记录"
                )
        except Exception as e:
            self.logger.error(f"静态检测执行失败: {e}", exc_info=True)
        # 如果获取session失败,尝试rollback
        try:
            async for session in get_session():
                await session.rollback()
        except:
            pass

    async def _cleanup_historical_unsubmitted_papers(self, session: AsyncSession):
        """
        清理历史遗留的未提交答卷

        在后台程序启动时执行一次全面检查，
        查找所有状态为 'finished' 的考试，收回其中状态仍为 'answering' 的答卷。

        Args:
            session: 数据库会话
        """
        # 查找所有已结束但仍存在未提交答卷的考试
        check_sql = """
            SELECT
                e.id as exam_db_id,
                e.exam_id,
                e.exam_name,
                e.status,
                COUNT(sp.id) as unsubmitted_count
            FROM exam e
            JOIN student_paper sp ON sp.exam_id = e.id
            WHERE e.status = :finished
              AND sp.status = :answering
            GROUP BY e.id, e.exam_id, e.exam_name, e.status
            ORDER BY e.id
        """

        result = await session.execute(
            text(check_sql),
            {"finished": ExamStatus.FINISHED, "answering": "answering"}
        )

        exams_with_unsubmitted = result.fetchall()

        if not exams_with_unsubmitted:
            self.logger.info("历史遗留答卷检查完成：无需要清理的未提交答卷")
            return

        self.logger.warning(
            f"发现 {len(exams_with_unsubmitted)} 场考试存在未提交的答卷，开始清理..."
        )

        total_collected = 0
        for row in exams_with_unsubmitted:
            exam_db_id = row.exam_db_id
            exam_name = row.exam_name
            unsubmitted_count = row.unsubmitted_count

            self.logger.info(
                f"正在清理考试 [{exam_name}] (ID: {exam_db_id}) "
                f"的 {unsubmitted_count} 份未提交答卷..."
            )

            # 收回该考试的所有未提交答卷
            await self._collect_unsubmitted_papers(session, exam_db_id, exam_name)
            total_collected += unsubmitted_count

        await session.commit()
        self.logger.info(f"历史遗留答卷清理完成，共收回 {total_collected} 份答卷")

    async def _run_loop(self):
        """后台任务主循环"""
        self.logger.info(f"考试状态管理后台进程已启动，检查间隔: {self.check_interval} 秒")

        # 启动时执行一次历史遗留问题的清理
        try:
            async for session in get_session():
                try:
                    await self._cleanup_historical_unsubmitted_papers(session)
                    break
                except Exception as e:
                    self.logger.error(f"清理历史遗留答卷时出错: {e}")
                    await session.rollback()
                    break
        except Exception as e:
            self.logger.error(f"获取数据库会话进行历史清理时出错: {e}")

        # 进入主循环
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