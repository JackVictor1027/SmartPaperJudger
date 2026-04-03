"""
PDF 生成服务

将 Markdown 格式的个性化学习反馈内容转换为 PDF 文件。
使用 fpdf2 库，支持中文显示。
"""

import os
import logging
from fpdf import FPDF

logger = logging.getLogger(__name__)

# Windows 系统常见中文字体路径
_FONT_CANDIDATES = [
    "C:/Windows/Fonts/msyh.ttc",   # 微软雅黑
    "C:/Windows/Fonts/simsun.ttc",  # 宋体
    "C:/Windows/Fonts/simhei.ttf",  # 黑体
]

# 反馈文件存储根目录
FEEDBACK_ROOT = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "assets", "feedback"
)


def _find_chinese_font() -> str:
    """查找系统中可用的中文字体"""
    for path in _FONT_CANDIDATES:
        if os.path.exists(path):
            return path
    raise FileNotFoundError(
        "未找到中文字体文件。请确保系统中安装了微软雅黑(msyh.ttc)、宋体(simsun.ttc)或黑体(simhei.ttf)字体。"
    )


class FeedbackPDF(FPDF):
    """个性化反馈 PDF 文档"""

    def __init__(self):
        super().__init__()
        self.set_auto_page_break(auto=True, margin=20)

        # 加载中文字体
        font_path = _find_chinese_font()
        self.add_font("Chinese", "", font_path, uni=True)
        self.add_font("Chinese", "B", font_path, uni=True)

    def header(self):
        """页眉"""
        self.set_font("Chinese", "B", 9)
        self.set_text_color(150, 150, 150)
        self.cell(0, 8, "SmartPaperJudger 智能阅卷系统 - 个性化学习反馈报告", align="C", new_x="LMARGIN", new_y="NEXT")
        self.set_draw_color(200, 200, 200)
        self.line(10, self.get_y(), 200, self.get_y())
        self.ln(4)

    def footer(self):
        """页脚"""
        self.set_y(-15)
        self.set_font("Chinese", "", 8)
        self.set_text_color(150, 150, 150)
        self.cell(0, 10, f"第 {self.page_no()} / {{nb}} 页", align="C")


def generate_pdf(markdown_content: str, student_sid: str, exam_id: str) -> str:
    """
    将 Markdown 内容生成为 PDF 文件

    Args:
        markdown_content: Markdown 格式的反馈内容
        student_sid: 学生学号（用于创建学生文件夹）
        exam_id: 考试编号（用于命名文件）

    Returns:
        str: 生成的 PDF 文件的绝对路径
    """
    # 确保输出目录存在: assets/feedback/{学号}/
    student_dir = os.path.join(FEEDBACK_ROOT, student_sid)
    os.makedirs(student_dir, exist_ok=True)

    # PDF 文件名
    pdf_filename = f"feedback_{exam_id}.pdf"
    pdf_path = os.path.join(student_dir, pdf_filename)

    # 创建 PDF 文档
    pdf = FeedbackPDF()
    pdf.alias_nb_pages()
    pdf.add_page()

    # 解析 Markdown 并写入 PDF
    _render_markdown_to_pdf(pdf, markdown_content)

    # 输出 PDF
    pdf.output(pdf_path)
    logger.info(f"PDF 文件已生成: {pdf_path}")

    return pdf_path


def _render_markdown_to_pdf(pdf: FeedbackPDF, md: str):
    """将 Markdown 内容渲染到 PDF 中"""
    lines = md.split("\n")
    i = 0

    while i < len(lines):
        line = lines[i].rstrip()

        # 空行
        if not line:
            i += 1
            continue

        # 水平分割线
        if line.strip() == "---":
            pdf.ln(3)
            pdf.set_draw_color(200, 200, 200)
            pdf.line(10, pdf.get_y(), 200, pdf.get_y())
            pdf.ln(5)
            i += 1
            continue

        # 标题
        if line.startswith("# "):
            _write_title(pdf, line[2:], size=18)
            i += 1
            continue
        if line.startswith("## "):
            _write_title(pdf, line[3:], size=14)
            i += 1
            continue
        if line.startswith("### "):
            _write_title(pdf, line[4:], size=12)
            i += 1
            continue

        # 表格
        if line.startswith("|"):
            table_lines = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                table_lines.append(lines[i].strip())
                i += 1
            _write_table(pdf, table_lines)
            continue

        # 有序列表
        stripped = line.lstrip()
        if len(stripped) > 2 and stripped[0].isdigit() and stripped[1] == ".":
            indent = len(line) - len(stripped)
            _write_ordered_item(pdf, stripped, indent)
            i += 1
            continue

        # 无序列表
        if stripped.startswith("- "):
            indent = len(line) - len(stripped)
            _write_unordered_item(pdf, stripped[2:], indent)
            i += 1
            continue

        # 代码块
        if stripped.startswith("```"):
            code_lines = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1  # 跳过结束的 ```
            _write_code_block(pdf, "\n".join(code_lines))
            continue

        # 普通段落
        _write_paragraph(pdf, line)
        i += 1


def _write_title(pdf: FeedbackPDF, text: str, size: int):
    """写入标题"""
    pdf.set_font("Chinese", "B", size)
    pdf.set_text_color(30, 30, 30)
    # 清理 Markdown 格式标记
    clean_text = _clean_md_formatting(text)
    pdf.ln(4)
    pdf.multi_cell(0, size * 0.6, clean_text, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)


def _write_paragraph(pdf: FeedbackPDF, text: str):
    """写入段落文本"""
    pdf.set_font("Chinese", "", 10)
    pdf.set_text_color(50, 50, 50)

    # 处理 Markdown 格式
    segments = _parse_inline_formatting(text)
    for seg_text, seg_bold in segments:
        if seg_bold:
            pdf.set_font("Chinese", "B", 10)
        else:
            pdf.set_font("Chinese", "", 10)
        pdf.write(6, seg_text)

    pdf.ln(6)


def _write_table(pdf: FeedbackPDF, table_lines: list[str]):
    """写入表格"""
    if len(table_lines) < 2:
        return

    # 解析表格数据
    rows = []
    for line in table_lines:
        # 跳过分隔行
        if all(c in "|-: " for c in line):
            continue
        cells = [c.strip() for c in line.split("|")[1:-1]]
        rows.append(cells)

    if not rows:
        return

    num_cols = len(rows[0])
    if num_cols == 0:
        return

    # 计算列宽
    page_width = 190
    col_widths = [page_width / num_cols] * num_cols

    # 调整列宽：第一列宽一些
    if num_cols >= 3:
        col_widths[0] = page_width * 0.25
        remaining = page_width - col_widths[0]
        for j in range(1, num_cols):
            col_widths[j] = remaining / (num_cols - 1)

    pdf.set_font("Chinese", "", 9)

    for row_idx, row in enumerate(rows):
        # 补齐列数
        while len(row) < num_cols:
            row.append("")

        if row_idx == 0:
            # 表头
            pdf.set_font("Chinese", "B", 9)
            pdf.set_fill_color(230, 240, 255)
            pdf.set_text_color(30, 30, 30)
        else:
            pdf.set_font("Chinese", "", 9)
            pdf.set_text_color(50, 50, 50)

        # 计算行高
        max_lines = 1
        for j, cell in enumerate(row):
            clean = _clean_md_formatting(cell)
            cell_lines = max(1, (len(clean) * 2) // int(col_widths[j]) + 1)
            max_lines = max(max_lines, cell_lines)

        row_height = max(7, max_lines * 6)

        x_start = pdf.get_x()
        y_start = pdf.get_y()

        # 检查是否需要换页
        if y_start + row_height > pdf.h - 20:
            pdf.add_page()
            y_start = pdf.get_y()

        for j, cell in enumerate(row):
            clean = _clean_md_formatting(cell)
            x = x_start + sum(col_widths[:j])
            pdf.set_xy(x, y_start)
            pdf.multi_cell(
                col_widths[j], 6, clean,
                border=1,
                fill=(row_idx == 0),
                new_x="RIGHT", new_y="TOP"
            )

        pdf.set_xy(x_start, y_start + row_height)

    pdf.ln(3)


def _write_ordered_item(pdf: FeedbackPDF, text: str, indent: int):
    """写入有序列表项"""
    pdf.set_font("Chinese", "", 10)
    pdf.set_text_color(50, 50, 50)
    left_margin = 10 + indent * 4
    pdf.set_x(left_margin)
    # 提取序号和内容
    dot_pos = text.find(".")
    if dot_pos > 0:
        num = text[:dot_pos]
        content = text[dot_pos + 1:].strip()
        content = _clean_md_formatting(content)
        pdf.multi_cell(0, 6, f"{num}. {content}", new_x="LMARGIN", new_y="NEXT")
    else:
        pdf.multi_cell(0, 6, _clean_md_formatting(text), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(1)


def _write_unordered_item(pdf: FeedbackPDF, text: str, indent: int):
    """写入无序列表项"""
    pdf.set_font("Chinese", "", 10)
    pdf.set_text_color(50, 50, 50)
    left_margin = 10 + indent * 4
    pdf.set_x(left_margin)
    clean = _clean_md_formatting(text)
    pdf.multi_cell(0, 6, f"  • {clean}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(1)


def _write_code_block(pdf: FeedbackPDF, code: str):
    """写入代码块"""
    pdf.set_font("Chinese", "", 9)
    pdf.set_text_color(40, 40, 40)
    pdf.set_fill_color(245, 245, 245)

    for line in code.split("\n"):
        if pdf.get_y() > pdf.h - 25:
            pdf.add_page()
        pdf.set_x(15)
        pdf.cell(180, 5, line, fill=True, new_x="LMARGIN", new_y="NEXT")

    pdf.ln(3)


def _clean_md_formatting(text: str) -> str:
    """清理 Markdown 行内格式标记"""
    import re
    # 移除加粗标记
    text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)
    # 移除斜体标记
    text = re.sub(r'\*(.+?)\*', r'\1', text)
    # 移除行内代码标记
    text = re.sub(r'`(.+?)`', r'\1', text)
    return text


def _parse_inline_formatting(text: str) -> list[tuple[str, bool]]:
    """
    解析行内 Markdown 格式，返回 [(text, is_bold), ...] 的列表
    """
    import re
    segments = []
    pattern = re.compile(r'\*\*(.+?)\*\*')

    last_end = 0
    for match in pattern.finditer(text):
        if match.start() > last_end:
            segments.append((text[last_end:match.start()], False))
        segments.append((match.group(1), True))
        last_end = match.end()

    if last_end < len(text):
        segments.append((text[last_end:], False))

    return segments if segments else [(_clean_md_formatting(text), False)]
