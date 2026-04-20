"""DOCX 生成公共工具：字体设置、段落样式、文档初始化、JSON 加载。"""
import json
import re
from docx import Document
from docx.oxml.ns import qn
from docx.shared import Pt


def create_doc():
    doc = Document()
    style = doc.styles["Normal"]
    style.font.size = Pt(11)
    style.font.name = "Microsoft YaHei"
    style.element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
    return doc


def set_chinese_font(run, font_name="Microsoft YaHei"):
    run.font.name = font_name
    run.font.element.rPr.rFonts.set(qn("w:eastAsia"), font_name)


def add_styled_para(doc, text, bold=False, indent=False):
    p = doc.add_paragraph()
    if indent:
        p.paragraph_format.left_indent = Pt(18)
    run = p.add_run(text)
    run.bold = bold
    set_chinese_font(run)
    return p


def add_table(doc, headers, rows):
    from docx.enum.table import WD_TABLE_ALIGNMENT
    table = doc.add_table(rows=1 + len(rows), cols=len(headers), style="Table Grid")
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.text = h
        for run in cell.paragraphs[0].runs:
            run.bold = True
            set_chinese_font(run)
    for r_idx, row in enumerate(rows):
        for c_idx, val in enumerate(row):
            cell = table.rows[r_idx + 1].cells[c_idx]
            cell.text = str(val)
            for run in cell.paragraphs[0].runs:
                set_chinese_font(run)


def load_json(path):
    """加载 JSON 文件，统一处理中文引号、尾部逗号、单引号等常见 LLM 输出问题。"""
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()
    # 中文引号 → ASCII
    text = text.replace("\u201c", '"').replace("\u201d", '"')
    text = text.replace("\u2018", "'").replace("\u2019", "'")
    # 去尾部逗号
    text = re.sub(r",\s*([}\]])", r"\1", text)
    # 去行注释（// ...）
    text = re.sub(r'(?m)^\s*//.*$', '', text)
    return json.loads(text)
