"""审查各阶段产物质量。
用法: python review.py [--stage 1|2|3]
不指定 stage 时自动检测最新产物。"""
import json
import re
import sys
from pathlib import Path

PROJ = Path(__file__).resolve().parent.parent.parent.parent.parent
OUTPUT = PROJ / "output"


def load(path):
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()
    text = text.replace("\u201c", '"').replace("\u201d", '"')
    text = re.sub(r",\s*([}\]])", r"\1", text)
    return json.loads(text)


def detect_stage():
    if (OUTPUT / "tracking_result.json").exists():
        return 3
    if (OUTPUT / "metrics_result.json").exists():
        return 2
    if (OUTPUT / "analysis_result.json").exists():
        return 1
    return 0


def review_stage1():
    path = OUTPUT / "analysis_result.json"
    if not path.exists():
        return ["analysis_result.json 不存在"]
    data = load(path)
    issues = []

    if not data.get("title"):
        issues.append("缺少 title")
    if not data.get("objective"):
        issues.append("缺少 objective（需求目标）")
    if not data.get("features"):
        issues.append("features 为空，未提取任何功能")
    else:
        for i, f in enumerate(data["features"]):
            if not f.get("description"):
                issues.append(f"功能 {i+1}「{f.get('name','')}」缺少 description")

    pages = data.get("pages", [])
    if not pages:
        issues.append("pages 为空，未识别任何页面")
    else:
        for p in pages:
            desc = p.get("description", "")
            if not any(kw in desc for kw in ["原生", "H5", "待确认"]):
                issues.append(f"页面「{p.get('name','')}」未标注原生/H5/待确认")

    for t in data.get("tags", []):
        if not t.get("prd_source"):
            issues.append(f"标签「{t.get('name','')}」缺少 prd_source（明确提出/功能隐含）")

    for exp in data.get("ab_experiments", []):
        if not exp.get("original_text"):
            issues.append(f"AB实验「{exp.get('name','')}」缺少 original_text（PRD原文摘录）")

    if not data.get("notes"):
        issues.append("notes（待确认问题）为空，通常不太可能没有任何待确认项")

    return issues


def review_stage2():
    path = OUTPUT / "metrics_result.json"
    if not path.exists():
        return ["metrics_result.json 不存在"]
    data = load(path)
    issues = []

    sections = data.get("sections", [])
    if not sections:
        issues.append("sections 为空，未设计任何指标")
        return issues

    section_names = [s.get("name", "").lower() for s in sections]
    if not any("大盘" in n for n in section_names):
        issues.append("缺少「大盘指标」板块")

    all_metrics = []
    for sec in sections:
        for m in sec.get("metrics", []):
            all_metrics.append(m)
            if not m.get("formula"):
                issues.append(f"指标「{m.get('name','')}」缺少计算公式")
            if not m.get("importance"):
                issues.append(f"指标「{m.get('name','')}」缺少重要性标注")

    if len(all_metrics) < 3:
        issues.append(f"指标总数仅 {len(all_metrics)} 个，通常至少需要 5 个以上")

    return issues


def review_stage3():
    path = OUTPUT / "tracking_result.json"
    if not path.exists():
        return ["tracking_result.json 不存在"]
    data = load(path)
    issues = []

    items = data.get("tracking_items", [])
    if not items:
        issues.append("tracking_items 为空")
        return issues

    if len(items) > 15:
        issues.append(f"tracking_items 有 {len(items)} 个，超过 15 个上限")

    # 检查每个埋点项
    for item in items:
        eid = item.get("id", "?")
        if not item.get("event_name"):
            issues.append(f"埋点项 {eid} 缺少 event_name")
        if item.get("is_new") and not item.get("note"):
            issues.append(f"埋点项 {eid}「{item.get('event_name','')}」是新增事件但 note 为空，应说明参考了哪个已有事件")
        if not item.get("attributes"):
            issues.append(f"埋点项 {eid}「{item.get('event_name','')}」没有任何属性")

        # 命名规范：小写+下划线
        ename = item.get("event_name", "")
        if ename and not ename.startswith("$") and not re.match(r'^[a-z][a-z0-9_]*$', ename):
            issues.append(f"埋点项 {eid} 事件名「{ename}」不符合小写下划线命名规范")

    # 指标覆盖检查
    metrics = data.get("metrics", [])
    if metrics:
        all_events = {item.get("event_name", "") for item in items}
        all_attrs = set()
        for item in items:
            for a in item.get("attributes", []):
                all_attrs.add(a.get("name", ""))
        for m in metrics:
            formula = m.get("formula", "").lower()
            # 简单检查：公式里提到的事件名是否在 tracking_items 里
            if formula and not any(e.lower() in formula for e in all_events if e):
                issues.append(f"指标「{m.get('name','')}」的公式中未引用任何 tracking_items 中的事件，可能缺少对应埋点")

    # 标签检查
    for t in data.get("tags", []):
        if not t.get("priority"):
            issues.append(f"标签「{t.get('name','')}」缺少优先级（P0/P2）")
        if not t.get("consumption_scene"):
            issues.append(f"标签「{t.get('name','')}」缺少消费场景")

    return issues


REVIEWERS = {1: review_stage1, 2: review_stage2, 3: review_stage3}


def main():
    stage = None
    if "--stage" in sys.argv:
        idx = sys.argv.index("--stage")
        if idx + 1 < len(sys.argv):
            stage = int(sys.argv[idx + 1])

    if stage is None:
        stage = detect_stage()

    if stage == 0:
        print("output/ 下没有任何产物，无法审查。")
        return 1

    stage_names = {1: "需求分析", 2: "指标体系", 3: "埋点方案"}
    print(f"=== 审查阶段{stage}：{stage_names.get(stage, '')} ===\n")

    issues = REVIEWERS[stage]()

    if issues:
        print(f"⚠ 发现 {len(issues)} 个问题:\n")
        for i, issue in enumerate(issues, 1):
            print(f"  {i}. {issue}")
        return 1
    else:
        print("✓ 审查通过，质量合格。")
        return 0


if __name__ == "__main__":
    sys.exit(main())
