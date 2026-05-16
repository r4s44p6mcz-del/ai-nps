# NPS 报告设计层样式定义抽取

来源：`/Users/yr/Downloads/NPS 4月解读.html`

本文件只抽取 **设计层定义**，不把 PPT / 报告页面的固定版式直接套到后台 UI。后台 UI 应继承品牌、语义、排版气质和数据表达方式，但在布局、交互、字号、信息密度上必须重新设计。

## 1. 设计气质

该报告的视觉关键词：

- **严肃诊断**：不是营销感，也不是普通数据后台，强调结论可信、证据充分。
- **结论先行**：每页先给一句判断，再给数据证据。
- **管理层友好**：大数字、关键标签、少而强的图表，帮助快速判断优先级。
- **品牌克制**：Lime 是强信号色，不是背景主色；深森林绿用于高级感和章节感。
- **数据有温度**：用户原声使用 quote，风险使用红色，避免只有表格和模型。

后台 UI 的转译原则：

- 工作台：浅色、高密度、可长时间操作。
- Dashboard：可使用报告感大数字和结论卡。
- 自动报告：可以最大程度继承该 HTML 的叙事视觉。

## 2. 色彩系统

### 核心品牌色

| 语义 | Token | Value | 使用规则 |
| --- | --- | --- | --- |
| 品牌强调 | `--nps-lime` | `#B4D719` | 当前状态、核心结论、正向变化、主按钮、关键节点 |
| 次级强调 | `--nps-lime-mid` | `#D9EC74` | 图表辅助色、浅色强调边界 |
| 轻强调背景 | `--nps-lime-soft` | `#ECF5B9` | 当前对象背景、提示块、轻量 AI 标识 |
| 深森林绿 | `--nps-teal-deep` | `#1E2F2B` | 深色报告块、章节封面、强反差区域 |
| 森林绿 | `--nps-teal` | `#3A534E` | 次级文本、专业信息、弱标题 |
| 暖奶油 | `--nps-cream` | `#FCEDE0` | 报告背景、深色区文字、温暖强调 |
| 墨黑 | `--nps-ink` | `#181818` | 主文字、关键数值、深色卡片 |
| 白色 | `--nps-white` | `#FFFFFF` | 卡片、面板、表格背景 |

### 中性色

该报告不使用复杂灰阶，而是用 `ink` 和 `white` 的透明度构成层级：

| Token | Value | 使用规则 |
| --- | --- | --- |
| `--nps-ink-04` | `rgba(24,24,24,.04)` | 极轻底纹 |
| `--nps-ink-06` | `rgba(24,24,24,.06)` | 轻边框、图表轨道 |
| `--nps-ink-08` | `rgba(24,24,24,.08)` | 表格行线、面板边界 |
| `--nps-ink-12` | `rgba(24,24,24,.12)` | 分割线 |
| `--nps-ink-24` | `rgba(24,24,24,.24)` | 强边框、标签边框 |
| `--nps-ink-40` | `rgba(24,24,24,.40)` | 弱文本、辅助编号 |
| `--nps-ink-60` | `rgba(24,24,24,.60)` | 次级正文 |
| `--nps-white-08` | `rgba(255,255,255,.08)` | 深色面板内轻卡片 |
| `--nps-white-12` | `rgba(255,255,255,.12)` | 深色分割线 |
| `--nps-white-24` | `rgba(255,255,255,.24)` | 深色边框 |
| `--nps-white-40` | `rgba(255,255,255,.40)` | 深色弱文本 |
| `--nps-white-60` | `rgba(255,255,255,.60)` | 深色次级正文 |
| `--nps-white-80` | `rgba(255,255,255,.80)` | 深色正文 |

### 风险色

报告大量使用红色表达 Detractor、负向贡献和严重问题。建议纳入正式 token：

| 语义 | Token | Value | 使用规则 |
| --- | --- | --- | --- |
| 风险主色 | `--nps-danger` | `#C75D5D` | Detractor、负向条形、严重问题标签 |
| 风险深色 | `--nps-danger-deep` | `#9C3C3C` | 风险标题、重大负面结论 |
| 风险浅底 | `--nps-danger-soft` | `#FDE8E8` | 风险卡片背景 |
| 深色底风险文字 | `--nps-danger-on-dark` | `#FFB7B7` | 深色背景上的风险指标 |
| 预警色 | `--nps-warning` | `#FFD96A` | 中度预警、需关注但非负向 |

使用约束：

- Lime 不用于风险，避免“品牌色”和“风险色”语义冲突。
- 红色只用于真实风险、Detractor、严重负面、模型警示。
- `cream` 不作为后台大面积底色，可用于报告或局部强调。

## 3. 字体系统

报告使用：

```css
--font-display: 'Space Grotesk','Noto Sans SC',system-ui,sans-serif;
--font-body: 'Manrope','Noto Sans SC',system-ui,sans-serif;
--font-cjk: 'Noto Sans SC','Manrope',system-ui,sans-serif;
--font-mono: 'JetBrains Mono',ui-monospace,monospace;
```

后台 UI 建议：

| 场景 | 字体 | 规则 |
| --- | --- | --- |
| 页面标题 / 大数字 | `Space Grotesk + Noto Sans SC` | 保留报告气质，但字号压缩 |
| 正文 / 控件 | `Noto Sans SC / Manrope` | 中文可读性优先 |
| 数字 / 月份 / 指标 | `JetBrains Mono` | 右对齐、tabular numbers |
| 标签 / eyebrow | `Manrope` | uppercase，字距 `.08em-.14em` |

## 4. 排版层级转译

报告基于 1920x1080，字号非常大。后台不能直接继承字号，只继承层级关系。

| 报告层级 | 报告字号 | 后台工作台建议 | Dashboard / 报告建议 |
| --- | --- | --- | --- |
| Mega number | 128-240px | 不使用 | 96-180px |
| Page title | 72px | 28-36px | 48-72px |
| Section title | 48px | 22-28px | 36-48px |
| H3 | 36px | 18-22px | 28-36px |
| Body | 22-26px | 13-16px | 18-24px |
| Label | 14-18px | 11-13px | 13-16px |

排版规则：

- 关键结论可以大，但普通操作界面必须紧凑。
- 数字必须右对齐或固定宽度，避免表格抖动。
- 中文正文行高后台建议 `1.45-1.6`，报告页可到 `1.7`。

## 5. 组件语义

### Strip

报告中的 `strip` 是页面元信息条。

后台转译：

- Panel 上方口径条：月份、样本量、模型版本、更新时间。
- Dashboard 小节标题：`VOC DASHBOARD · 2026-04`。
- 分析节点标题：`DRIVER MODEL · SHAPLEY`。

### KPI Card

报告卡片变体：

- default：白底普通指标。
- tint：浅绿底，当前对象或轻强调。
- ink：黑底，强结论或反差洞察。
- green：品牌强调，关键结果。
- danger：建议新增，风险与负向问题。

后台转译：

- 指标总览卡。
- 当前问题核心指标卡。
- 模型质量卡。
- 问卷质量 KPI 卡。

### Bar Row

报告用大条形表达排行和贡献。

后台转译：

- 选项分布。
- 模块贡献排行。
- 负向率排行。
- LLM 主题提及率与 Detractor 占比。

工作台中条形高度建议从报告的 `36px` 降到 `8-14px`。

### Quote

报告用左边框 quote 表示用户原声。

后台转译：

- 主观反馈证据卡。
- LLM 聚类的代表性原声。
- 选项与文本不一致案例。
- 行动建议的证据引用。

语义颜色：

- Lime：正向或典型证据。
- Ink：中性或解释性证据。
- Danger：负向、严重问题、Detractor 原声。

### Tag / Pill

后台转译：

- NPS 人群：Promoter / Passive / Detractor。
- 模型状态：可信 / 样本不足 / 共线性高。
- 问题严重度：低 / 中 / 高。
- Pipeline 状态：已计算 / 待 LLM / 已复核。

## 6. 布局规则

报告版式不直接用于后台。建议分三种场景：

### 工作台

- 浅色背景，白色面板。
- 小圆角 `8-12px`。
- 面板间距 `12-16px`。
- 首屏保持可操作，不做封面。
- 使用报告 token，但不使用巨型标题。

### Dashboard

- 可以出现大 KPI、深色总结块、浅绿强调区。
- 适合“结论先行 + 证据卡 + 图表”的组合。
- 可承接报告页的视觉表达，但必须支持筛选、钻取、跨月。

### 自动报告 / 汇报模式

- 可以最大程度复用报告视觉：章节封面、大数字、页脚、agenda。
- 后台应提供“从分析结果生成报告”的能力，而不是把报告页面当后台本体。

## 7. 建议 CSS Token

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

  --font-display: 'Space Grotesk','Noto Sans SC',system-ui,sans-serif;
  --font-body: 'Manrope','Noto Sans SC',system-ui,sans-serif;
  --font-cjk: 'Noto Sans SC','Manrope',system-ui,sans-serif;
  --font-mono: 'JetBrains Mono',ui-monospace,monospace;
}
```

