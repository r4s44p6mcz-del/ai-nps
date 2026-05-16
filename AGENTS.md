# AGENTS.md

## 语言

- 除非有明确的要求，使用中文回复问题。

## 输出级别

- 不要担心 token 耗尽，总是按照最高标准输出内容。

## Python 虚拟环境

- 使用 `uv` 管理 Python 虚拟环境。
- 除非项目另有说明，统一 Python 虚拟环境目录为 `$HOME/.base-env/`。

## Obsidian

- 使用 skills `obsidian-cli` 执行与 Obsidian 相关的读写。
- 使用 Obsidian CLI 操作 Obsidian 中的活跃仓库。
- 任何文件写入 Obsidian 前使用 skills `obsidian-markdown` 文件的格式进行优化，使之符合 Obsidian 的最佳实践，包括提取标签，优化标题等操作。
- `OBS`、`笔记仓库` 是 `Obsidian` 的别名。
- 与法律相关的内容，均存储在根目录 `Law` 下。
- 与汽车相关的内容，均存储在根目录 `汽车` 下。

## NPS 前端设计风格

本项目是严谨的 NPS 问卷管理、分析的 AI Native 系统。前端应参考 Prism 项目与 `/Users/yr/Downloads/NPS 4月解读.html` 的设计语言，但必须区分 **PPT / 报告视觉** 与 **业务后台 UI** 的差异。

### 设计定位

- 后台 UI 首先是业务人员长期使用的分析系统，不是宣传页，也不是 PPT 页面照搬。
- 页面第一屏应呈现可操作的系统工作台，而不是营销式 landing page。
- 工作台应围绕 NPS 分析主线组织：月份 → 模块 → 问题 → 评分 / 选项 / 主观文本 → 模型贡献 → LLM 证据 → 行动建议。
- Dashboard 和自动报告模块可以更强继承报告感：结论先行、大数字、KPI 卡、章节化叙事、用户原声证据。
- Harness 是分析透明机制，不应被理解为单独的视觉模块堆叠；凡 LLM 介入节点都应透明展示 prompt、模型、上下文、参数、输出结构和运行记录。

### 品牌色与语义色

优先使用以下设计 token：

```css
:root {
  --nps-lime: #B4D719;
  --nps-lime-mid: #D9EC74;
  --nps-lime-soft: #ECF5B9;
  --nps-teal: #3A534E;
  --nps-teal-deep: #1E2F2B;
  --nps-cream: #FCEDE0;
  --nps-ink: #181818;
  --nps-white: #FFFFFF;

  --nps-danger: #C75D5D;
  --nps-danger-deep: #9C3C3C;
  --nps-danger-soft: #FDE8E8;
  --nps-danger-on-dark: #FFB7B7;
  --nps-warning: #FFD96A;

  --nps-ink-04: rgba(24,24,24,.04);
  --nps-ink-06: rgba(24,24,24,.06);
  --nps-ink-08: rgba(24,24,24,.08);
  --nps-ink-12: rgba(24,24,24,.12);
  --nps-ink-24: rgba(24,24,24,.24);
  --nps-ink-40: rgba(24,24,24,.40);
  --nps-ink-60: rgba(24,24,24,.60);

  --nps-white-08: rgba(255,255,255,.08);
  --nps-white-12: rgba(255,255,255,.12);
  --nps-white-24: rgba(255,255,255,.24);
  --nps-white-40: rgba(255,255,255,.40);
  --nps-white-60: rgba(255,255,255,.60);
  --nps-white-80: rgba(255,255,255,.80);
}
```

使用规则：

- `--nps-lime` 是品牌强调色，用于当前状态、核心结论、主按钮、关键 Pipeline 节点和正向变化。
- `--nps-lime-soft` 用于轻量强调背景、当前对象背景、AI/LLM 介入提示。
- `--nps-teal-deep` 用于深色总结块、报告封面、强对比区域，不应大面积用于后台工作台背景。
- `--nps-cream` 可用于报告背景或局部温暖强调，后台主背景不应大面积使用奶油色。
- 风险、Detractor、严重负向、模型警示必须使用 danger 色系，避免用 Lime 表达风险。
- 页面整体避免单一绿色主题，应以浅色工作台为主，辅以 Lime、Teal、Ink、Danger 的清晰语义。

### 字体与排版

推荐字体 token：

```css
:root {
  --font-display: 'Space Grotesk','Noto Sans SC',system-ui,sans-serif;
  --font-body: 'Manrope','Noto Sans SC',system-ui,sans-serif;
  --font-cjk: 'Noto Sans SC','Manrope',system-ui,sans-serif;
  --font-mono: 'JetBrains Mono',ui-monospace,monospace;
}
```

排版规则：

- 页面标题、核心数字可使用 `--font-display`，但后台工作台字号必须克制。
- 正文、控件、面板内容优先保证中文可读性。
- 月份、指标、样本量、模型数值、置信区间使用 `--font-mono` 或等宽数字，数字列右对齐。
- 报告页可保留大标题和大数字；后台工作台不直接继承 1920×1080 报告字号。
- 标签、eyebrow、模型名称可使用 uppercase + 适度字距，但后台字号建议控制在 `11px-13px`。

### 页面风格

- 默认使用浅色模式：浅绿灰 / 白色背景，白色面板，Ink 主文本，Lime 强调。
- 面板、工具栏、表格和卡片应保持高信息密度，适合业务人员长期使用。
- 工作台卡片可使用 `8px-12px` 圆角；Dashboard / 自动报告可使用更接近报告的直角或小圆角风格。
- 不要把报告中的固定 slide 布局、页码、章节封面、巨大留白直接用于后台主工作台。
- 左侧导航、顶部月份 / 样本口径、中心分析 Pipeline、右侧证据 / Harness 透明层应形成稳定的系统布局。
- 问卷展示页必须保持与真实问卷一致的层级、条件分支和递进关系。
- 用户原声、主观反馈证据、LLM 聚类代表样本应使用 quote / evidence card 语义，并保留可追溯性。
- KPI 卡应支持 default、tint、ink、green、danger 等语义变体。

### 报告叙事到后台能力

前端功能设计应吸收 `NPS 4月解读.html` 的叙事逻辑，至少覆盖：

- 样本与口径：月份、样本量、车型 / 区域 / 车龄分层、小样本提示。
- NPS 基础读数：Promoter / Passive / Detractor、NPS、95% CI、月度变化显著性。
- 体验表现：一级模块、产品子维度、问题级评分与选项分布。
- 传统模型：相关分析、回归、VIF、Shapley、R²、IPA、高驱动低表现。
- LLM 主观题分析：主题聚类、情绪、严重度、归因、证据原文、行动建议。
- 问卷质量审计：勾选与开放题一致率、开放题有效率、平均勾选数、高分强负面比例、其他占比、访谈意愿覆盖率。
- Dashboard：月度经营看板、跨月对比、分层钻取、专项问题跟踪。
- 自动报告：从分析结果生成月度诊断报告，结论必须可回溯到数据、模型、LLM 输出和原始证据。

### 参考文档

- `docs/nps_ui_style_tokens_from_report.md`
- `docs/nps_report_narrative_to_backend_capabilities.md`
- `docs/nps_report_style_extraction.md`
