# BeatTrack 2.2 — 埋点方案生成工具（Kiro Skill 版）

> 更新时间：2026-04-20

音乐 APP 团队内部工具，用于自动化埋点方案设计。输入产品需求文档，结合历史埋点资料，通过 Kiro CLI 交互式分析，分阶段生成结构化的埋点方案。

## 迭代说明

### 2.2（当前版本）

**可靠性提升**：
- `save_json.py` 增强：统一处理中文引号、行注释、尾部逗号等 LLM 常见输出问题
- `parse_docs.py` 新增 `--max-chars` 参数，大文件自动截断防止撑爆 context window
- XLSX 无搜索词时只输出概览（行数、列名、前 5 行样例），不再全量 dump

**可维护性提升**：
- 抽取 `docx_utils.py` 公共模块，消除四个 DOCX 生成脚本的重复代码
- 统一 JSON 加载逻辑（中文引号、尾部逗号、行注释），所有脚本共用 `load_json()`
- 修正 `output-format.md` 中"阶段二"→"阶段三"的描述错误
- 统一 agent 配置中 `tools` 和 `allowedTools`，消除权限不一致

**新功能**：
- **独立审查 agent** — `beattrack-check`（Ctrl+Shift+C），有自己的 prompt、resources、工具权限，独立 context 不污染生成上下文。启动自动跑 `review.py` 结构检查，然后 AI 做深度业务审查。可移植，不依赖 subagent
- **断点续跑** — 每个阶段开始前自动检测已有产物，中断后可从上次位置继续
- **自动归档** — 阶段三完成后自动将需求文档+埋点设计归档到 `history/`，下次可作为参考

### 2.1

**架构升级**：从 PowerShell 脚本编排升级为 Kiro CLI Skill + Agent 架构，遵循 [Agent Skills](https://agentskills.io) 开放规范，skill 自包含可移植。

**流程拆分**：不再一步到底生成埋点方案，拆为三个阶段，每个阶段都需要数据产品确认后才继续：
- **阶段一：需求分析** — 解析 PRD，输出需求分析文档（含功能梳理、标签需求、AB 实验审查、数仓支持需求、待确认问题），生成 DOCX 到 output/
- **阶段二：设计指标** — 基于确认的需求理解，设计大盘指标 + 功能指标体系，每个指标含计算公式
- **阶段三：生成埋点** — 查整合表、参考历史设计，由指标倒推埋点项，确认后生成最终文件

**其他改进**：
- 支持多轮修订，不用从头跑
- 启动时 hook 自动检查环境和可用文档
- 不再依赖 Windows + WSL + PowerShell，任何有 kiro-cli + Python 3 的环境都能用
- 模型可在 agent 配置中指定

### 2.0

- 双击 `tracking.ps1` 一次性生成全部输出，中间无确认环节
- PDF 解析升级为 pdfplumber（含表格提取）
- 整合表支持按关键词过滤查询
- Review HTML 内嵌 PDF.js，离线可用
- TF-IDF 加权页码定位
- 输出自动归档

### 1.0

- 双击 `tracking.ps1` 一次性生成，PyPDF2 纯文本解析，硬编码 prompt

## 架构说明

```
BeatTrack2.2/
│
├── .kiro/
│   ├── agents/
│   │   ├── beattrack.json       ─── 生成 Agent（分析→指标→埋点，自动跑结构检查）
│   │   └── beattrack-check.json ─── 审查 Agent（AI 深度业务审查，可选）
│   │
│   └── skills/
│       └── tracking-design/ ─────── Skill（会干什么活，自包含，可移植）
│           ├── SKILL.md               流程指令：分析需求 → 设计指标 → 生成埋点
│           ├── scripts/
│           │   ├── check.py           环境与资料完整性检查
│           │   ├── review.py          各阶段产物质量审查
│           │   ├── docx_utils.py      DOCX 生成公共模块
│           │   ├── parse_docs.py      文档解析（PDF/DOCX/XLSX）
│           │   ├── save_json.py       JSON 保存（含 LLM 输出修复）
│           │   ├── generate_analysis_docx.py   需求分析文档生成
│           │   ├── generate_metrics_docx.py    指标体系文档生成
│           │   ├── generate_docx.py            埋点设计文档生成
│           │   └── generate_review_html.py     双栏评审 HTML 生成
│           └── references/
│               ├── tracking-rules.md  埋点设计规则
│               └── output-format.md   JSON 输出格式定义
│
├── input/   ─── 数据输入：用户放入的需求文档（PDF/DOCX）
├── output/  ─── 数据输出：生成的分析文档和埋点方案
├── history/ ─── 参考资料：埋点整合表 + 历史需求的埋点设计（阶段三完成后自动归档）
│
├── requirements.txt ─── Python 依赖
├── pack.sh          ─── 打包脚本（不含历史数据）
└── README.md
```

**Skill 是"怎么做"**：流程、脚本、规则，完全自包含，可以拿到别的项目或别的 AI 工具中使用。

**外面是"用什么做"**：input/ 是原料，history/ 是参考资料，output/ 是产出物，每个项目不同。

**Agent 是"谁来做"**：指定模型、工具权限，把 skill 和数据串起来。

## 快速开始

### 1. 安装 Kiro CLI

参考 [官方安装文档](https://kiro.dev/docs/cli/installation/)，在终端中安装并登录。

### 2. 安装 Python 依赖

```bash
pip install -r requirements.txt
```

### 3. 准备历史资料

将埋点整合表和历史需求放入 `history/` 目录（详见下方「历史资料准备」）。

### 4. 启动

```bash
cd /path/to/BeatTrack2.2
kiro-cli agent set-default beattrack
kiro-cli chat
```

## 使用流程

每个阶段生成完后，agent 自动跑 `review.py` 做结构性检查（格式、规范、覆盖率），不通过自行修正。通过后你可以选择：
- 直接继续下一阶段
- 按 `Ctrl+Shift+C` 切到审查 agent 做 AI 深度业务审查（可选但推荐）

```
beattrack agent                    beattrack-check agent
    │                                      │
    ├─ 阶段一：生成 → review.py 自动检查    │
    │  「按 Ctrl+Shift+C 深度审查           │
    │   或直接继续」                         │
    │                          ──────►     ├─ AI 深度审查
    │                          ◄──────     │  通过/不通过
    ├─ 阶段二 ...                           │
    └─ 阶段三 ...                           │
```

### 阶段一：分析需求

```
你：分析 input/AI写歌功能.pdf
AI：（解析 PRD，生成需求分析 → 自动结构检查通过）
    结构检查通过。按 Ctrl+Shift+C 可做 AI 深度审查，或直接告诉我继续下一阶段。
```

数据产品打开 output/ 里的分析文档，确认：
- 需求理解是否准确
- 标签口径是否需要补充定义
- AB 实验方案是否有问题
- 数仓支持是否需要提前排期
- 待确认问题的答案

### 阶段二：设计指标

```
你：设计指标
AI：（设计指标体系 → 自动结构检查通过 → 展示）

你：渗透率的分母用月活不用日活 / 补充一个"创作完成率"
AI：（修改后重新检查展示）
```

### 阶段三：生成埋点

```
你：生成埋点（可附带补充说明，如"整合表全量解析，参考 history/漫游优化第三期"）
AI：（查整合表、看历史设计，由指标倒推埋点项，展示摘要，等你确认）

你：可以，生成吧
AI：（生成 → 结构检查通过 → 生成 DOCX + Review HTML，自动归档到 history/）
```

### 断点续跑

如果中途 context 断了或退出了，重新进入后直接说下一阶段的触发词：

```
你：设计指标
AI：（检测到已有阶段一产物，直接加载继续）
```

### 多轮修订

生成完成后可以直接在对话中要求修改，不用从头跑：

```
第3个埋点项的 app_scene 枚举值从27开始，帮我改一下重新生成
```

## 历史资料准备

首次使用前需整理历史埋点资料：

```
history/
├── 埋点整合表.xlsx          # 从飞书导出的全量埋点整合表
├── 需求A/
│   ├── 需求A-需求文档.pdf
│   └── 需求A-埋点设计.docx
├── 需求B/
│   └── ...
```

历史资料越丰富，生成的方案风格越统一、事件复用率越高。阶段三完成后会自动归档本次资料。

## 输出文件

| 文件 | 阶段 | 说明 |
|------|------|------|
| `output/analysis_result.json` | 分析 | 需求分析结构化数据 |
| `output/{需求名}-需求分析_{时间戳}.docx` | 分析 | 需求分析文档（功能、标签、AB实验、数仓需求、待确认问题） |
| `output/metrics_result.json` | 指标 | 指标体系结构化数据 |
| `output/{需求名}-指标体系_{时间戳}.docx` | 指标 | 指标体系文档（大盘指标 + 功能指标，含计算公式） |
| `output/tracking_result.json` | 埋点 | 结构化埋点方案 |
| `output/{需求名}-埋点设计_{时间戳}.docx` | 埋点 | 格式化埋点设计文档，可直接用于评审 |
| `output/{需求名}-Review_{时间戳}.html` | 埋点 | 双栏联动评审页（PDF.js 内嵌，离线可用） |

### Review HTML 说明

- 左栏：原始 PDF 完整渲染
- 右栏：埋点方案所有板块
- 点击右栏任意板块 → 左栏自动跳转到 PRD 对应页码（TF-IDF 加权匹配）
- 单个 HTML 文件，无需网络，可直接发给同事评审

## 快捷键

| 快捷键 | 作用 |
|--------|------|
| `Ctrl+Shift+B` | 切换到生成 agent（beattrack） |
| `Ctrl+Shift+C` | 切换到审查 agent（beattrack-check） |

## 打包分发

```bash
bash pack.sh
```

生成 `BeatTrack2.2.tar.gz`（不含历史数据），发给同事后解压即可使用。历史数据单独通过内部网盘共享。

## 注意事项

- `input/` 目录仅支持 PDF 和 DOCX 格式
- 所有文件以 UTF-8 编码读写
- skill 目录下的 `pdfjs.min.js` 和 `pdfjs.worker.min.js` 用于 Review HTML 生成，勿删
- 本 skill 遵循 [Agent Skills](https://agentskills.io) 开放规范，可在支持该规范的其他工具中使用
