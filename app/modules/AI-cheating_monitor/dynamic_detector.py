"""
动态作弊监测器

在考试进行中，通过以下方式监测考生行为异常：
1. 屏幕切换/缩放监测 - 检测考生是否频繁切换浏览器标签或窗口
2. 异常行为模式检测 - 基于答题时间模式分析
3. 摄像头人脸监测 - 检测考生是否长时间左顾右盼或离开摄像头
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
from collections import defaultdict

logger = logging.getLogger(__name__)


@dataclass
class BehaviorEvent:
    """考生行为事件"""
    student_id: int
    exam_id: str
    event_type: str      # tab_switch / window_blur / rapid_answer / idle / face_away / no_face
    timestamp: datetime
    details: str = ""


@dataclass
class DynamicDetectionResult:
    """动态监测结果"""
    student_id: int
    exam_id: str
    risk_level: str      # high / medium / low
    event_type: str
    description: str
    details: str = ""
    detected_at: datetime = field(default_factory=datetime.now)


class DynamicCheatingDetector:
    """
    动态作弊监测器

    接收前端上报的考生行为事件，根据规则判断是否存在作弊嫌疑。
    """

    # 阈值配置
    TAB_SWITCH_HIGH_THRESHOLD = 5       # 标签切换次数 >= 5 视为高风险
    TAB_SWITCH_MEDIUM_THRESHOLD = 3     # 标签切换次数 >= 3 视为中风险
    WINDOW_BLUR_HIGH_THRESHOLD = 5      # 窗口失焦次数 >= 5 视为高风险
    WINDOW_BLUR_MEDIUM_THRESHOLD = 3    # 窗口失焦次数 >= 3 视为中风险
    RAPID_ANSWER_THRESHOLD = 3          # 连续快速答题次数 >= 3 视为可疑
    FACE_AWAY_HIGH_THRESHOLD = 5        # 脸部偏离次数 >= 5 视为高风险
    FACE_AWAY_MEDIUM_THRESHOLD = 3      # 脸部偏离次数 >= 3 视为中风险
    NO_FACE_HIGH_THRESHOLD = 7          # 无人脸次数 >= 7 视为高风险（且才插入记录）
    NO_FACE_MEDIUM_THRESHOLD = 7        # 无人脸次数 >= 7 视为中风险

    def __init__(
        self,
        tab_switch_high: int = None,
        tab_switch_medium: int = None,
        window_blur_high: int = None,
        window_blur_medium: int = None,
    ):
        self.tab_switch_high = tab_switch_high or self.TAB_SWITCH_HIGH_THRESHOLD
        self.tab_switch_medium = tab_switch_medium or self.TAB_SWITCH_MEDIUM_THRESHOLD
        self.window_blur_high = window_blur_high or self.WINDOW_BLUR_HIGH_THRESHOLD
        self.window_blur_medium = window_blur_medium or self.WINDOW_BLUR_MEDIUM_THRESHOLD

        # 行为事件缓存 (exam_id -> student_id -> event_type -> count)
        self._event_counts: dict[str, dict[int, dict[str, int]]] = defaultdict(
            lambda: defaultdict(lambda: defaultdict(int))
        )

    def record_event(self, event: BehaviorEvent) -> Optional[DynamicDetectionResult]:
        """
        记录一个行为事件并检查是否触发作弊检测

        Args:
            event: 行为事件

        Returns:
            如果触发检测阈值则返回 DynamicDetectionResult，否则返回 None
        """
        exam_key = event.exam_id
        student_id = event.student_id
        event_type = event.event_type

        # 更新计数
        self._event_counts[exam_key][student_id][event_type] += 1
        count = self._event_counts[exam_key][student_id][event_type]

        # 检查是否达到阈值
        result = None

        if event_type == "tab_switch":
            result = self._check_tab_switch(exam_key, student_id, count, event)
        elif event_type == "window_blur":
            result = self._check_window_blur(exam_key, student_id, count, event)
        elif event_type == "rapid_answer":
            result = self._check_rapid_answer(exam_key, student_id, count, event)
        elif event_type == "face_away":
            result = self._check_face_away(exam_key, student_id, count, event)
        elif event_type == "no_face":
            result = self._check_no_face(exam_key, student_id, count, event)

        return result

    def _check_tab_switch(
        self, exam_id: str, student_id: int, count: int, event: BehaviorEvent
    ) -> Optional[DynamicDetectionResult]:
        """检查标签切换是否达到阈值"""
        if count < self.tab_switch_medium:
            return None

        if count >= self.tab_switch_high:
            risk_level = "high"
        else:
            risk_level = "medium"

        return DynamicDetectionResult(
            student_id=student_id,
            exam_id=exam_id,
            risk_level=risk_level,
            event_type="tab_switch",
            description=f"考试期间切换浏览器标签 {count} 次",
            details=f"累计切换次数: {count}, 阈值: 高风险>={self.tab_switch_high}, 中风险>={self.tab_switch_medium}",
            detected_at=datetime.now(),
        )

    def _check_window_blur(
        self, exam_id: str, student_id: int, count: int, event: BehaviorEvent
    ) -> Optional[DynamicDetectionResult]:
        """检查窗口失焦是否达到阈值"""
        if count < self.window_blur_medium:
            return None

        if count >= self.window_blur_high:
            risk_level = "high"
        else:
            risk_level = "medium"

        return DynamicDetectionResult(
            student_id=student_id,
            exam_id=exam_id,
            risk_level=risk_level,
            event_type="window_blur",
            description=f"考试期间离开考试窗口 {count} 次",
            details=f"累计离开次数: {count}",
            detected_at=datetime.now(),
        )

    def _check_rapid_answer(
        self, exam_id: str, student_id: int, count: int, event: BehaviorEvent
    ) -> Optional[DynamicDetectionResult]:
        """检查快速答题是否达到阈值"""
        if count < self.RAPID_ANSWER_THRESHOLD:
            return None

        return DynamicDetectionResult(
            student_id=student_id,
            exam_id=exam_id,
            risk_level="medium",
            event_type="rapid_answer",
            description=f"连续快速作答 {count} 次",
            details=f"快速作答次数: {count}",
            detected_at=datetime.now(),
        )

    def _check_face_away(
        self, exam_id: str, student_id: int, count: int, event: BehaviorEvent
    ) -> Optional[DynamicDetectionResult]:
        """检查脸部偏离屏幕是否达到阈值"""
        if count < self.FACE_AWAY_MEDIUM_THRESHOLD:
            return None

        if count >= self.FACE_AWAY_HIGH_THRESHOLD:
            risk_level = "high"
        else:
            risk_level = "medium"

        return DynamicDetectionResult(
            student_id=student_id,
            exam_id=exam_id,
            risk_level=risk_level,
            event_type="face_away",
            description=f"考试期间脸部偏离屏幕 {count} 次",
            details=f"累计偏离次数: {count}, 阈值: 高风险>={self.FACE_AWAY_HIGH_THRESHOLD}, 中风险>={self.FACE_AWAY_MEDIUM_THRESHOLD}",
            detected_at=datetime.now(),
        )

    def _check_no_face(
        self, exam_id: str, student_id: int, count: int, event: BehaviorEvent
    ) -> Optional[DynamicDetectionResult]:
        """检查无人脸检测是否达到阈值"""
        if count < self.NO_FACE_MEDIUM_THRESHOLD:
            return None

        if count >= self.NO_FACE_HIGH_THRESHOLD:
            risk_level = "high"
        else:
            risk_level = "medium"

        return DynamicDetectionResult(
            student_id=student_id,
            exam_id=exam_id,
            risk_level=risk_level,
            event_type="no_face",
            description=f"考试期间摄像头未检测到人脸 {count} 次",
            details=f"累计未检测到次数: {count}, 阈值: 高风险>={self.NO_FACE_HIGH_THRESHOLD}, 中风险>={self.NO_FACE_MEDIUM_THRESHOLD}",
            detected_at=datetime.now(),
        )

    def get_event_summary(self, exam_id: str, student_id: int) -> dict:
        """获取某学生在某场考试中的行为事件汇总"""
        return dict(self._event_counts.get(exam_id, {}).get(student_id, {}))

    def clear_exam(self, exam_id: str):
        """清理某场考试的行为事件缓存"""
        if exam_id in self._event_counts:
            del self._event_counts[exam_id]
            logger.info(f"已清理考试 {exam_id} 的动态监测缓存")

    def clear_student(self, exam_id: str, student_id: int):
        """清理某学生在某场考试中的行为事件缓存"""
        if exam_id in self._event_counts and student_id in self._event_counts[exam_id]:
            del self._event_counts[exam_id][student_id]
