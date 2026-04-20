import sys
from datetime import datetime
from pathlib import Path

from docx_utils import create_doc, add_styled_para, load_json


def generate(data, output_dir="output"):
    doc = create_doc()
    title = data.get("title", "需求分析")

    doc.add_heading(f"【{title}】需求分析", level=0)

    doc.add_heading("需求目标", level=1)
    doc.add_paragraph(data.get("objective", ""))

    doc.add_heading("需求背景", level=1)
    doc.add_paragraph(data.get("background", ""))

    features = data.get("features", [])
    if features:
        doc.add_heading("核心功能", level=1)
        for i, f in enumerate(features, 1):
            if isinstance(f, dict):
                add_styled_para(doc, f"{i}. {f.get('name', '')}", bold=True)
                doc.add_paragraph(f.get("description", ""))
            else:
                doc.add_paragraph(str(f), style="List Bullet")

    pages = data.get("pages", [])
    if pages:
        doc.add_heading("涉及页面", level=1)
        for p in pages:
            if isinstance(p, dict):
                add_styled_para(doc, p.get("name", ""), bold=True)
                doc.add_paragraph(p.get("description", ""))
            else:
                doc.add_paragraph(str(p), style="List Bullet")

    tags = data.get("tags", [])
    doc.add_heading("标签需求", level=1)
    if tags:
        for t in tags:
            src = t.get("prd_source", "")
            issue = t.get("clarity_issue", "")
            label = f"{t.get('name', '')}（{t.get('type', '')}，{src}）"
            add_styled_para(doc, label, bold=True)
            doc.add_paragraph(t.get("description", ""))
            if issue:
                doc.add_paragraph(f"⚠ 口径问题：{issue}")
    else:
        doc.add_paragraph("本需求不涉及标签需求。")

    ab = data.get("ab_experiments", [])
    doc.add_heading("AB 实验", level=1)
    if ab:
        for exp in ab:
            add_styled_para(doc, exp.get("name", ""), bold=True)
            doc.add_paragraph(exp.get("original_text", ""))
            for issue in exp.get("issues", []):
                doc.add_paragraph(f"⚠ {issue}")
    else:
        doc.add_paragraph("本需求不涉及 AB 实验。")

    drs = data.get("data_requirements", [])
    doc.add_heading("数仓支持需求", level=1)
    if drs:
        for dr in drs:
            add_styled_para(doc, dr.get("name", ""), bold=True)
            doc.add_paragraph(dr.get("description", ""))
            doc.add_paragraph(f"数据来源：{dr.get('source', '')}")
            doc.add_paragraph(f"更新频率：{dr.get('update_frequency', '')}")
    else:
        doc.add_paragraph("本需求不涉及数仓支持需求。")

    notes = data.get("notes", [])
    if notes:
        doc.add_heading("待确认问题", level=1)
        for n in notes:
            doc.add_paragraph(str(n), style="List Bullet")

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_path = Path(output_dir) / f"{title}-需求分析_{ts}.docx"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out_path))
    print(f"已生成: {out_path}")
    return str(out_path)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python generate_analysis_docx.py <json文件路径>")
        sys.exit(1)
    generate(load_json(sys.argv[1]))
