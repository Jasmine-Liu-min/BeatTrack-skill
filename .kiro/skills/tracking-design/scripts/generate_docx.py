import sys
from datetime import datetime
from pathlib import Path

from docx_utils import create_doc, set_chinese_font, add_styled_para, add_table, load_json


def generate(data, output_dir="output"):
    doc = create_doc()
    title = data.get("title", "埋点方案")

    doc.add_heading(f"【{title}】", level=0)

    doc.add_heading("需求目标", level=1)
    doc.add_paragraph(data.get("objective", ""))

    doc.add_heading("需求背景", level=1)
    doc.add_paragraph(data.get("background", ""))

    features = data.get("features", [])
    if features:
        doc.add_heading("核心功能", level=1)
        for f in features:
            if isinstance(f, dict):
                add_styled_para(doc, f.get("name", ""), bold=True)
                doc.add_paragraph(f.get("description", ""))
            else:
                doc.add_paragraph(str(f), style="List Bullet")

    metrics = data.get("metrics", [])
    if metrics:
        doc.add_heading("关注指标", level=1)
        add_table(
            doc,
            ["指标名称", "文字描述", "计算公式", "重要性"],
            [[m.get("name", ""), m.get("description", ""), m.get("formula", ""), m.get("importance", "")] for m in metrics],
        )

    doc.add_heading("埋点设计", level=1)
    for item in data.get("tracking_items", []):
        idx = item.get("id", "")
        scene = item.get("scene", "")
        event_name = item.get("event_name", "")
        is_new = item.get("is_new", False)
        note = item.get("note", "")
        attrs = item.get("attributes", [])

        add_styled_para(doc, f"{idx}.{scene}", bold=True)

        event_label = f"事件名：{event_name}"
        if is_new:
            event_label += "（新增）"
        add_styled_para(doc, event_label)

        if note:
            add_styled_para(doc, note)

        if attrs:
            add_styled_para(doc, "属性名：")
            for a in attrs:
                add_styled_para(doc, f"-{a['name']}={a.get('value', '')}", indent=True)

        doc.add_paragraph("")

    tags = data.get("tags", [])
    doc.add_heading("标签需求", level=1)
    if tags:
        add_table(
            doc,
            ["标签名称", "类型", "说明", "消费场景", "更新频率", "PRD来源", "口径问题", "优先级"],
            [[t.get("name", ""), t.get("type", ""), t.get("description", ""),
              t.get("consumption_scene", t.get("source", "")), t.get("update_frequency", ""),
              t.get("prd_source", ""), t.get("clarity_issue", ""), t.get("priority", "")] for t in tags],
        )
    else:
        doc.add_paragraph("本需求不涉及标签需求。")

    ab_experiments = data.get("ab_experiments", [])
    doc.add_heading("AB 实验需求", level=1)
    if ab_experiments:
        for exp in ab_experiments:
            add_styled_para(doc, exp.get("name", ""), bold=True)
            add_styled_para(doc, "实验方案原文：", bold=True)
            doc.add_paragraph(exp.get("original_text", ""))
            review = exp.get("review", {})
            if review:
                add_styled_para(doc, "审查结论：", bold=True)
                doc.add_paragraph(f"控制变量：{review.get('control_variable', '')}")
                doc.add_paragraph(f"分流方式：{review.get('traffic_split', '')}")
                doc.add_paragraph(f"实验指标：{review.get('metrics', '')}")
                doc.add_paragraph(f"实验周期：{review.get('duration', '')}")
                issues = review.get("issues", [])
                if issues:
                    add_styled_para(doc, "发现的问题：", bold=True)
                    for issue in issues:
                        doc.add_paragraph(issue, style="List Bullet")
                suggestions = review.get("suggestions", [])
                if suggestions:
                    add_styled_para(doc, "建议：", bold=True)
                    for s in suggestions:
                        doc.add_paragraph(s, style="List Bullet")
            doc.add_paragraph("")
    else:
        doc.add_paragraph("本需求不涉及 AB 实验。")

    data_reqs = data.get("data_requirements", [])
    doc.add_heading("大数据加工需求", level=1)
    if data_reqs:
        for dr in data_reqs:
            add_styled_para(doc, dr.get("name", ""), bold=True)
            doc.add_paragraph(dr.get("description", ""))
            doc.add_paragraph(f"数据粒度：{dr.get('granularity', '')}")
            fields = dr.get("fields", [])
            if fields:
                doc.add_paragraph(f"核心字段：{', '.join(fields)}")
            doc.add_paragraph(f"数据来源：{dr.get('source', '')}")
            doc.add_paragraph(f"更新频率：{dr.get('update_frequency', '')}")
            doc.add_paragraph("")
    else:
        doc.add_paragraph("本需求不涉及大数据加工需求。")

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_path = Path(output_dir) / f"{title}-埋点设计_{ts}.docx"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out_path))
    print(f"已生成: {out_path}")
    return str(out_path)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python generate_docx.py <json文件路径>")
        sys.exit(1)
    generate(load_json(sys.argv[1]))
