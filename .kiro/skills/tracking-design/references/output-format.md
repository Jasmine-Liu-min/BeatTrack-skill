# 埋点方案 JSON 输出格式

此格式用于阶段三最终输出。阶段一的分析 JSON 和阶段二的指标 JSON 格式见 SKILL.md。

严格输出以下 JSON（不要用 markdown 代码块包裹）：

```json
{
  "title": "需求名称",
  "objective": "需求目标，1-2句话",
  "background": "需求背景，1-2句话",
  "features": [
    {
      "name": "功能名称",
      "description": "从需求文档中提炼的功能描述，写清楚用户操作路径和实现逻辑"
    }
  ],
  "metrics": [
    {
      "name": "指标名称",
      "description": "这个指标衡量什么",
      "formula": "计算公式，用事件和属性表达",
      "importance": "核心指标 / 重要 / 参考"
    }
  ],
  "tracking_items": [
    {
      "id": 1,
      "scene": "场景描述",
      "event_name": "事件英文名",
      "is_new": false,
      "note": "备注，没有备注则为空字符串",
      "attributes": [
        {
          "name": "属性英文名",
          "value": "值说明"
        }
      ]
    }
  ],
  "tags": [
    {
      "name": "标签名称",
      "type": "用户标签 / 内容标签 / 策略标签",
      "description": "标签说明",
      "consumption_scene": "消费场景：谁用、在哪用、怎么用",
      "update_frequency": "T+1 / 实时 / 手动",
      "prd_source": "明确提出 / 功能隐含",
      "clarity_issue": "口径问题说明，无问题则为空字符串",
      "priority": "P0（上线前置依赖）/ P2（可后续补充）"
    }
  ],
  "ab_experiments": [
    {
      "name": "实验名称",
      "original_text": "从 PRD 中原文摘录的实验方案描述，保持原文不动",
      "review": {
        "control_variable": "控制变量审查结论",
        "traffic_split": "分流方式审查结论",
        "metrics": "实验指标审查结论",
        "duration": "实验周期审查结论",
        "issues": ["发现的问题1"],
        "suggestions": ["建议1"]
      }
    }
  ],
  "data_requirements": [
    {
      "name": "数据表名称（建议命名）",
      "description": "这张表用来做什么",
      "granularity": "数据粒度",
      "fields": ["核心字段1", "核心字段2"],
      "source": "基于什么数据加工",
      "update_frequency": "更新频率"
    }
  ]
}
```

如果某类需求不存在，对应字段设为空数组 `[]`。
