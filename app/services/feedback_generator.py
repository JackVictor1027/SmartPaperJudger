"""
个性化学习反馈生成服务

读取学生答卷数据，根据答题情况使用规则分析生成个性化学习反馈。
反馈内容以 Markdown 格式输出，固定模板格式。
"""

import logging
from typing import Optional
from datetime import datetime

logger = logging.getLogger(__name__)

# 题型中文映射
QUESTION_TYPE_MAP = {
    "single_choice": "单选题",
    "multi_choice": "多选题",
    "short_answer": "简答题",
    "code": "编程题",
}


def generate_feedback_markdown(
    student_name: str,
    student_sid: str,
    class_name: str,
    exam_name: str,
    subject: str,
    total_score: float,
    total_points: float,
    rank_in_class: Optional[int],
    total_students: int,
    answers: list[dict],
    start_time: Optional[str] = None,
    end_time: Optional[str] = None,
) -> str:
    """
    生成个性化学习反馈的 Markdown 内容

    Args:
        student_name: 学生姓名
        student_sid: 学号
        class_name: 班级名称
        exam_name: 考试名称
        subject: 考试科目
        total_score: 学生总分
        total_points: 考试满分
        rank_in_class: 班级排名
        total_students: 班级总人数
        answers: 答题详情列表，每项包含：
            - question_id: 题目ID
            - question_description: 题目描述
            - question_type: 题目类型
            - student_answer: 学生答案
            - correct_answer: 正确答案
            - score: 得分
            - max_point: 满分
            - options: 选项（选择题）
            - analysis: 解析
        start_time: 考试开始时间
        end_time: 考试结束时间

    Returns:
        str: Markdown 格式的反馈内容
    """
    score_percentage = (total_score / total_points * 100) if total_points > 0 else 0

    # 分析各类题型表现
    type_analysis = _analyze_by_type(answers)

    # 找出答错的题目
    wrong_answers = [a for a in answers if a.get("score", 0) < a.get("max_point", 0)]
    correct_answers = [a for a in answers if a.get("score", 0) >= a.get("max_point", 0)]

    # 生成总体评价
    overall_comment = _generate_overall_comment(score_percentage, rank_in_class, total_students)

    # 生成亮点分析
    highlights = _generate_highlights(correct_answers, type_analysis)

    # 生成不足分析
    weaknesses = _generate_weaknesses(wrong_answers, type_analysis)

    # 生成个性化建议
    suggestions = _generate_suggestions(wrong_answers, type_analysis, score_percentage)

    # 生成时间字符串
    now = datetime.now().strftime("%Y年%m月%d日 %H:%M")

    # 构建完整 Markdown
    md = f"""# 个性化学习反馈报告

---

## 基本信息

| 项目 | 内容 |
|------|------|
| **学生姓名** | {student_name} |
| **学号** | {student_sid} |
| **班级** | {class_name} |
| **考试名称** | {exam_name} |
| **考试科目** | {subject or '-'} |
| **考试时间** | {start_time or '-'} ~ {end_time or '-'} |
| **考试成绩** | {total_score} / {total_points}（得分率 {score_percentage:.1f}%）|
| **班级排名** | 第 {rank_in_class or '-'} 名 / 共 {total_students} 人 |

---

## 一、总体评价

{overall_comment}

---

## 二、答题表现分析

### 2.1 各题型得分情况

| 题型 | 满分 | 得分 | 得分率 |
|------|------|------|--------|
"""

    for q_type, info in type_analysis.items():
        type_name = QUESTION_TYPE_MAP.get(q_type, q_type)
        rate = (info["score"] / info["max_point"] * 100) if info["max_point"] > 0 else 0
        md += f"| {type_name} | {info['max_point']:.1f} | {info['score']:.1f} | {rate:.1f}% |\n"

    md += f"""
### 2.2 答题正确率

- **答对题目数**：{len(correct_answers)} / {len(answers)}
- **答错题目数**：{len(wrong_answers)} / {len(answers)}

---

## 三、答题亮点

{highlights}

---

## 四、不足之处

{weaknesses}

---

## 五、个性化学习建议

{suggestions}

---

## 六、各题详细分析

"""

    for i, ans in enumerate(answers, 1):
        type_name = QUESTION_TYPE_MAP.get(ans.get("question_type", ""), ans.get("question_type", ""))
        is_correct = ans.get("score", 0) >= ans.get("max_point", 0)
        status = "[正确]" if is_correct else "[错误/不完整]"

        md += f"""### 第 {i} 题（{type_name}，{ans.get('max_point', 0)} 分）

**题目**：{_truncate(ans.get('question_description', ''), 200)}

**你的答案**：{_format_answer(ans.get('student_answer', ''), ans.get('question_type', ''))}

**参考答案**：{_format_answer(ans.get('correct_answer', ''), ans.get('question_type', ''))}

**得分**：{ans.get('score', 0):.1f} / {ans.get('max_point', 0)} —— {status}

"""
        if ans.get("analysis"):
            md += f"**解析**：{ans['analysis']}\n\n"

    md += f"""---

*报告生成时间：{now}*

*本报告由 SmartPaperJudger 智能阅卷系统自动生成，仅供参考。*
"""

    return md


def _analyze_by_type(answers: list[dict]) -> dict:
    """按题型分析得分情况"""
    type_analysis = {}
    for ans in answers:
        q_type = ans.get("question_type", "unknown")
        if q_type not in type_analysis:
            type_analysis[q_type] = {"score": 0.0, "max_point": 0.0, "count": 0, "correct": 0}
        type_analysis[q_type]["score"] += ans.get("score", 0)
        type_analysis[q_type]["max_point"] += ans.get("max_point", 0)
        type_analysis[q_type]["count"] += 1
        if ans.get("score", 0) >= ans.get("max_point", 0):
            type_analysis[q_type]["correct"] += 1
    return type_analysis


def _generate_overall_comment(score_percentage: float,
                               rank: Optional[int],
                               total: int) -> str:
    """生成总体评价"""
    if score_percentage >= 90:
        comment = "本次考试表现优秀，知识掌握扎实，答题准确率高。"
    elif score_percentage >= 80:
        comment = "本次考试表现良好，大部分知识点掌握较好，但仍有提升空间。"
    elif score_percentage >= 70:
        comment = "本次考试表现中等，部分知识点掌握不够牢固，需要加强学习。"
    elif score_percentage >= 60:
        comment = "本次考试勉强及格，存在较多知识薄弱环节，需要认真复习巩固。"
    else:
        comment = "本次考试表现不理想，基础知识掌握不足，建议系统地重新学习和复习。"

    if rank and total:
        rank_percentage = rank / total * 100
        if rank_percentage <= 20:
            comment += f" 班级排名第 {rank} 名（共 {total} 人），位于班级前列，继续保持。"
        elif rank_percentage <= 50:
            comment += f" 班级排名第 {rank} 名（共 {total} 人），处于班级中上水平。"
        elif rank_percentage <= 80:
            comment += f" 班级排名第 {rank} 名（共 {total} 人），处于班级中等水平，仍有较大进步空间。"
        else:
            comment += f" 班级排名第 {rank} 名（共 {total} 人），排名靠后，需要加倍努力。"

    return comment


def _generate_highlights(correct_answers: list, type_analysis: dict) -> str:
    """生成答题亮点分析"""
    if not correct_answers:
        return "本次考试没有完全答对的题目，建议加强基础知识学习。"

    highlights = []
    for q_type, info in type_analysis.items():
        type_name = QUESTION_TYPE_MAP.get(q_type, q_type)
        if info["max_point"] > 0:
            rate = info["score"] / info["max_point"] * 100
            if rate >= 80:
                highlights.append(
                    f"**{type_name}**表现较好，得分率达到 {rate:.1f}%，"
                    f"共 {info['correct']}/{info['count']} 题完全正确。"
                )

    if not highlights:
        highlights.append("各题型表现均有待提高，建议全面复习。")

    return "\n\n".join(highlights)


def _generate_weaknesses(wrong_answers: list, type_analysis: dict) -> str:
    """生成不足之处分析"""
    if not wrong_answers:
        return "本次考试所有题目均答对，表现非常出色！请继续保持。"

    weaknesses = []

    # 按题型分析薄弱项
    for q_type, info in type_analysis.items():
        type_name = QUESTION_TYPE_MAP.get(q_type, q_type)
        if info["max_point"] > 0:
            rate = info["score"] / info["max_point"] * 100
            if rate < 60:
                weaknesses.append(
                    f"- **{type_name}**是本次考试的主要薄弱环节，得分率仅 {rate:.1f}%，"
                    f"失分较多，需要重点关注。"
                )

    # 逐题分析错误原因
    weaknesses.append("\n**错题分析：**\n")
    for ans in wrong_answers:
        q_type = ans.get("question_type", "")
        type_name = QUESTION_TYPE_MAP.get(q_type, q_type)
        desc = _truncate(ans.get("question_description", ""), 80)

        if q_type in ("single_choice", "multi_choice"):
            student_ans = ans.get("student_answer", "").strip()
            correct_ans = ans.get("correct_answer", "").strip()
            weaknesses.append(
                f"- {type_name}「{desc}」：选择了 {student_ans or '未作答'}，"
                f"正确答案为 {correct_ans}。"
            )
        elif q_type == "short_answer":
            student_ans = ans.get("student_answer", "").strip()
            weaknesses.append(
                f"- {type_name}「{desc}」："
                + ("未作答。" if not student_ans else "回答不够完整或准确，存在遗漏要点。")
            )
        elif q_type == "code":
            student_ans = ans.get("student_answer", "").strip()
            weaknesses.append(
                f"- {type_name}「{desc}」："
                + ("未提交代码。" if not student_ans else "代码实现存在逻辑错误或不符合规范。")
            )

    return "\n".join(weaknesses)


def _generate_suggestions(wrong_answers: list, type_analysis: dict,
                          score_percentage: float) -> str:
    """生成个性化学习建议"""
    suggestions = []

    # 根据错题题型给出建议
    weak_types = []
    for q_type, info in type_analysis.items():
        if info["max_point"] > 0:
            rate = info["score"] / info["max_point"] * 100
            if rate < 60:
                weak_types.append(q_type)

    if "single_choice" in weak_types or "multi_choice" in weak_types:
        suggestions.append(
            "1. **加强基础知识学习**：选择题得分率较低，说明对基本概念和知识点的理解不够深入。"
            "建议回归教材，系统梳理核心概念，通过做练习题巩固基础知识。"
        )

    if "short_answer" in weak_types:
        suggestions.append(
            "2. **提高主观题答题能力**：简答题得分不理想，可能存在答题不够完整、表述不够准确的问题。"
            "建议多练习主观题，学习条理化、结构化地组织答案，注意答题要点要全面覆盖。"
        )

    if "code" in weak_types:
        suggestions.append(
            "3. **强化编程实践**：编程题表现薄弱，说明编程能力有待提升。"
            "建议多动手编写代码，注重代码逻辑的严谨性和代码风格的规范性，"
            "同时加强对算法和数据结构的练习。"
        )

    # 根据总分给出建议
    if score_percentage < 60:
        suggestions.append(
            "4. **制定系统复习计划**：整体成绩偏低，建议制定详细的学习计划，"
            "从基础知识开始系统复习，循序渐进地提高。可以寻求老师和同学的帮助。"
        )
    elif score_percentage < 80:
        suggestions.append(
            "4. **针对性查漏补缺**：成绩处于中等水平，建议针对本次考试暴露的薄弱环节进行专项突破，"
            "同时巩固已有的知识基础。"
        )
    else:
        suggestions.append(
            "4. **保持并深化**：整体表现不错，建议继续保持良好的学习习惯，"
            "同时可以尝试更深入地探索相关知识点，拓宽知识面。"
        )

    # 检查是否有未作答的题目
    unanswered = [a for a in wrong_answers if not a.get("student_answer", "").strip()]
    if unanswered:
        suggestions.append(
            "5. **注意时间管理**：本次考试有未作答的题目，可能是时间分配不当所致。"
            "建议在考试中合理规划时间，优先解答有把握的题目。"
        )

    return "\n\n".join(suggestions)


def _truncate(text: str, max_len: int) -> str:
    """截断过长文本"""
    if not text:
        return ""
    text = text.replace("\n", " ").strip()
    if len(text) > max_len:
        return text[:max_len] + "..."
    return text


def _format_answer(answer: str, question_type: str) -> str:
    """格式化答案显示"""
    if not answer or not answer.strip():
        return "（未作答）"
    if question_type == "code":
        return f"\n```\n{answer}\n```"
    return answer
