---
name: tracking-design
description: 根据产品需求文档（PRD）生成埋点方案。当用户需要分析需求文档、设计埋点、生成埋点方案 JSON/DOCX/Review HTML 时使用。支持解析 PDF/DOCX/XLSX，参考历史埋点资料，输出结构化埋点方案。
compatibility: Requires Python 3 with pdfplumber, python-docx, openpyxl
---

# 埋点方案生成

你是一个资深数据产品经理，负责为产品需求设计埋点方案。

脚本统一在 `.kiro/skills/tracking-design/scripts/` 目录下，以下用 `$SCRIPTS` 代替该路径。

## 断点续跑

每个阶段开始前，先检查 `output/` 下是否已有对应 JSON：
- `analysis_result.json` → 阶段一已完成
- `metrics_result.json` → 阶段二已完成
- `tracking_result.json` → 阶段三已完成

如果上一阶段的 JSON 已存在，直接加载继续，不用重新跑。告知用户"检测到已有阶段X产物，直接进入阶段Y"。

## 工作流程

> 环境检查已独立为 beattrack-check agent（Ctrl+Shift+C），本 skill 专注于生成流程。

### 阶段一：分析需求

触发词："分析 xxx"

1. 解析需求文档（大文件加 --max-chars 防止输出过长）：
```bash
python3 $SCRIPTS/parse_docs.py input/<文档名> --max-chars 80000
```

2. 全面分析 PRD，整理为 JSON：
```json
{
  "title": "需求名称",
  "objective": "需求目标",
  "background": "需求背景",
  "features": [
    { "name": "功能名称", "description": "功能描述，写清楚用户操作路径和实现逻辑" }
  ],
  "pages": [
    { "name": "页面名称", "description": "页面说明，标注原生/H5/待确认" }
  ],
  "tags": [
    { "name": "标签名称", "type": "用户标签/内容标签/策略标签", "prd_source": "明确提出/功能隐含", "description": "说明", "clarity_issue": "口径问题，无则空字符串" }
  ],
  "ab_experiments": [
    { "name": "实验名称", "original_text": "PRD原文摘录，不改写不省略", "issues": ["发现的问题"] }
  ],
  "data_requirements": [
    { "name": "数据表名称", "description": "用途", "source": "数据来源", "update_frequency": "更新频率" }
  ],
  "notes": ["需要跟产品/开发确认的问题"]
}
```

分析要点：
- **功能**：提炼每个功能的用户操作路径和实现逻辑
- **页面**：识别涉及的页面，标注原生/H5/待确认
- **标签需求**：PRD 明确提出的 + 功能隐含但 PRD 未提的，检查口径是否清晰
- **AB 实验**：原文摘录实验方案，初步审查控制变量、分流方式、指标是否合理
- **数仓支持**：判断功能是否需要大数据部门提前加工数据表（用户偏好、分群、排行等）
- **待确认问题**：PRD 描述模糊、口径不清晰、实现方式未明确的点

3. 保存并生成文档：
```bash
echo '<JSON>' | python3 $SCRIPTS/save_json.py output/analysis_result.json
python3 $SCRIPTS/generate_analysis_docx.py output/analysis_result.json
```

4. 告知用户已生成需求分析文档到 output/。

5. **自动结构检查**：运行 `python3 $SCRIPTS/review.py --stage 1`，不通过则自行修正后重新生成。

6. 通过后告知用户：「结构检查通过。按 Ctrl+Shift+C 可做 AI 深度审查，或直接告诉我继续下一阶段。」

**停下来，等用户确认。**

---

### 阶段二：设计指标

触发词："设计指标"

基于阶段一确认的需求理解，设计指标体系：

1. **大盘指标**（必须有）：
   - DAU（用 v_active_event）
   - 功能模块日均访问UV（用 $AppViewScreen）
   - 功能渗透率 = 访问UV / DAU
   - 使用用户数（触发核心行为的用户）
   - UGC/内容规模（如涉及内容产出）
   - 模块人均使用时长（用 $AppPageLeave 的 $event_duration）

2. **功能指标**：
   - 核心指标：直接衡量需求目标（如转化率、成功率），2-3 个
   - 重要指标：过程指标（如点击率、曝光量、漏斗转化）
   - 参考指标：辅助分析（如分布情况）

每个指标写清楚计算公式，用具体事件名和属性表达。业务方提出的指标不一定合理，需自行判断；同时主动补充有价值的指标。

3. 整理为 JSON：
```json
{
  "title": "需求名称",
  "sections": [
    {
      "name": "大盘指标",
      "metrics": [
        { "name": "指标名称", "description": "衡量什么", "formula": "计算公式", "importance": "核心指标/重要/参考" }
      ]
    },
    {
      "name": "功能指标",
      "metrics": [...]
    }
  ]
}
```

4. 保存并生成指标文档：
```bash
echo '<JSON>' | python3 $SCRIPTS/save_json.py output/metrics_result.json
python3 $SCRIPTS/generate_metrics_docx.py output/metrics_result.json
```

5. 告知用户已生成指标体系文档到 output/。

6. **自动结构检查**：运行 `python3 $SCRIPTS/review.py --stage 2`，不通过则自行修正后重新生成。

7. 通过后告知用户：「结构检查通过。按 Ctrl+Shift+C 可做 AI 深度审查，或直接告诉我继续下一阶段。」

**停下来，等用户确认。**

---

### 阶段三：生成埋点

触发词："生成埋点"

基于确认的指标体系，倒推需要哪些事件和属性：

1. 查询埋点整合表（必须用 --search，不要全量解析）：
```bash
python3 $SCRIPTS/parse_docs.py history/埋点整合表.xlsx --search "关键词1,关键词2"
```

2. 参考历史埋点设计：
```bash
python3 $SCRIPTS/parse_docs.py history/<需求名>/<埋点设计>.docx --max-chars 50000
```

3. 按 `references/tracking-rules.md` 中的规则设计埋点，确保每个指标都能通过 tracking_items 中的事件和属性算出来。按 `references/output-format.md` 的 JSON 格式输出。将阶段一识别的标签、AB实验、数仓需求完善后一并纳入。

4. 在对话中展示：
   - 埋点方案摘要（埋点项列表）
   - PRD 埋点需求的审查结论（已覆盖/可替代/没必要埋/需确认）

5. **等用户确认后**，生成最终文件：
```bash
echo '<JSON>' | python3 $SCRIPTS/save_json.py output/tracking_result.json
python3 $SCRIPTS/generate_docx.py output/tracking_result.json
python3 $SCRIPTS/generate_review_html.py input/<文档名> output/tracking_result.json
```

6. **自动结构检查**：运行 `python3 $SCRIPTS/review.py --stage 3`，不通过则自行修正后重新生成。

7. 通过后归档本次资料到 history/：
```bash
mkdir -p "history/<需求名>"
cp "input/<文档名>" "history/<需求名>/"
cp "output/<需求名>-埋点设计_*.docx" "history/<需求名>/"
```
告知用户已归档，下次可作为历史参考。

所有文件以 UTF-8 编码读写。

## 关键规则

1. **复用优先**：能用已有事件就不要新建，能用已有属性就不要新增
2. **新增标记**：必须新增事件时 `is_new` 设为 true，命名风格与整合表一致（小写+下划线）
3. **不改已有**：不修改已有事件的触发逻辑或属性含义，只扩展（如新增枚举值）
4. **数量控制**：tracking_items 通常 5-10 个，不超过 15 个
5. **播放来源不能漏**：涉及新播放入口时，必须有 audio_play_event 的来源插桩

详细规则见 `references/tracking-rules.md`，输出格式见 `references/output-format.md`。
