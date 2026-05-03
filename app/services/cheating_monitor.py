"""
作弊监测后台服务

在考试状态变化时触发相应的作弊检测：
1. 考试进行中 → 动态监测（接收前端上报的行为事件）
2. 考试结束后 → 静态检测（分析主观题答案相似度）

该服务通过集成到 exam_status_process 中来运行，
在考试状态从 ongoing -> finished 时自动触发静态检测。
"""

import asyncio
import importlib
import logging
from datetime import datetime
from typing import Optional

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from database.pool import get_session
from database.dao.student import StudentQuery

logger = logging.getLogger(__name__)

# 动态使用 importlib 导入带连字符的模块
_static_detector_mod = importlib.import_module("app.modules.AI-cheating_monitor.static_detector")
_dynamic_detector_mod = importlib.import_module("app.modules.AI-cheating_monitor.dynamic_detector")

StaticCheatingDetector = _static_detector_mod.StaticCheatingDetector
DynamicCheatingDetector = _dynamic_detector_mod.DynamicCheatingDetector

# 全局动态监测器实例
_dynamic_detector: Optional[DynamicCheatingDetector] = None


def get_dynamic_detector() -> Optional[DynamicCheatingDetector]:
    """获取全局动态监测器实例"""
    return _dynamic_detector


def init_cheating_monitor():
    """初始化作弊监测服务"""
    global _dynamic_detector
    _dynamic_detector = DynamicCheatingDetector()
    logger.info("作弊监测服务已初始化")


async def run_static_detection(exam_db_id: int, exam_id_str: str, exam_name: str):
    """
    对一场刚结束的考试执行静态作弊检测

    Args:
        exam_db_id: 考试的数据库ID (exam.id)
        exam_id_str: 考试编号 (exam.exam_id 字符串)
        exam_name: 考试名称
    """
    logger.info(f"开始对考试 [{exam_name}] 执行静态作弊检测...")

    try:
        async for session in get_session():
            try:
                # 1. 获取该考试的所有主观题答题记录（包含学生姓名和题目描述）
                answers_sql = """
                    SELECT
                        er.student_id,
                        s.name as student_name,
                        er.question_id,
                        er.answer,
                        q.type as question_type,
                        q.description as question_description
                    FROM exam_record er
                    JOIN question q ON er.question_id = q.id
                    JOIN student s ON er.student_id = s.id
                    WHERE er.exam_id = :exam_id
                      AND q.type IN ('short_answer', 'code')
                      AND er.answer IS NOT NULL
                      AND er.answer != ''
                    ORDER BY er.question_id, er.student_id
                """
                result = await session.execute(
                    text(answers_sql),
                    {"exam_id": exam_id_str},
                )
                rows = result.fetchall()

                if not rows:
                    logger.info(f"考试 [{exam_name}] 没有主观题答题记录，跳过静态检测")
                    break

                answers = [dict(row._mapping) for row in rows]

                # 构建 question_id -> question_stem 的映射
                question_stem_map: dict[int, str] = {}
                for a in answers:
                    qid = a["question_id"]
                    qdesc = a.get("question_description", "")
                    if qid not in question_stem_map and qdesc:
                        question_stem_map[qid] = qdesc

                # 2. 执行静态检测
                detector = StaticCheatingDetector()
                detection_result = detector.detect(
                    exam_id=exam_id_str,
                    exam_name=exam_name,
                    answers=answers,
                )

                if not detection_result.detections:
                    logger.info(f"考试 [{exam_name}] 静态检测未发现可疑行为")
                    break

                # cheating_record.student_id 为 VARCHAR（存学号 sid），与 exam_record 整型 id 需映射
                id_set = set()
                for sim in detection_result.detections:
                    id_set.add(sim.student_a_id)
                    id_set.add(sim.student_b_id)
                student_query = StudentQuery(session)
                sid_map = await student_query.get_sid_map_by_ids(list(id_set))

                # 3. 将检测结果写入数据库
                now = datetime.now()
                for sim in detection_result.detections:
                    for internal_id in [sim.student_a_id, sim.student_b_id]:
                        sid = sid_map.get(internal_id)
                        if not sid:
                            logger.warning(
                                "静态检测跳过写入作弊记录：找不到学号 sid，student.id=%s",
                                internal_id,
                            )
                            continue
                        insert_sql = """
                            INSERT INTO cheating_record
                                (exam_id, student_id, capture_time, question_stem, description, punishment, report_url)
                            VALUES
                                (:exam_id, :student_id, :capture_time, :question_stem, :description, :punishment, :report_url)
                            ON CONFLICT DO NOTHING
                        """
                        await session.execute(
                            text(insert_sql),
                            {
                                "exam_id": exam_id_str,
                                "student_id": sid,
                                "capture_time": now,
                                "question_stem": question_stem_map.get(sim.question_id, ""),
                                "description": sim.details,
                                "punishment": detector.get_punishment(sim.risk_level),
                                "report_url": sim.details,
                            },
                        )

                await session.commit()
                logger.info(
                    f"考试 [{exam_name}] 静态检测完成，"
                    f"发现 {detection_result.total_flagged} 对可疑作答，"
                    f"已写入 {detection_result.total_flagged * 2} 条作弊记录"
                )
                break

            except Exception as e:
                logger.error(f"静态检测执行失败: {e}", exc_info=True)
                await session.rollback()
                break
    except Exception as e:
        logger.error(f"获取数据库会话失败: {e}")


def cleanup_finished_exam(exam_id_str: str):
    """清理已结束考试在动态监测器中的缓存"""
    if _dynamic_detector:
        _dynamic_detector.clear_exam(exam_id_str)
        logger.info(f"已清理考试 {exam_id_str} 的动态监测缓存")
