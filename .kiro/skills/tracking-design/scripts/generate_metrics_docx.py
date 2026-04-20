import sys
from datetime import datetime
from pathlib import Path

from docx_utils import create_doc, add_styled_para, load_json


def generate(data, output_dir="output"):
    doc = create_doc()
    title = data.get("title", "指标体系")

    doc.add_heading(f"【{title}】指标体系", level=0)

    for section in data.get("sections", []):
        doc.add_heading(section.get("name", ""), level=1)
        for m in section.get("metrics", []):
            add_styled_para(doc, f"{m.get('name', '')}（{m.get('importance', '')}）", bold=True)
            doc.add_paragraph(m.get("description", ""))
            doc.add_paragraph(f"计算公式：{m.get('formula', '')}")
            doc.add_paragraph("")

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_path = Path(output_dir) / f"{title}-指标体系_{ts}.docx"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out_path))
    print(f"已生成: {out_path}")
    return str(out_path)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python generate_metrics_docx.py <json文件路径>")
        sys.exit(1)
    generate(load_json(sys.argv[1]))
