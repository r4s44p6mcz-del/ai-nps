# NPS 4月解读 HTML 样式抽取

来源文件：`/Users/yr/Downloads/NPS 4月解读.html`

本文件抽取该 HTML 的视觉语言，用于后续 NPS AI Native 系统前端设计。该页面本质是 **1920x1080 报告型页面 / 演示稿式诊断报告**，不是普通 Web App。因此应抽取其品牌、排版、数据表达和结论呈现方式，再转译为可交互系统，而不是直接复制 slide 布局。

## 1. 视觉定位

该页面的风格可以概括为：

- **Editorial Diagnostic Report**：大标题、大数字、章节化叙事、强观点表达。
- **Executive Analytics**：KPI 卡、条形图、数据表、置信区间、驱动因素等管理层读法。
- **AVATR / Prism Brand**：Lime 作为核心强调色，深森林绿作为高级感底色，Cream 作为报告背景。
- **高密度但高秩序**：内容多，但依靠固定栅格、强字号层级、标签系统和大片留白保持可读。

对系统前端的启发：

- 工作台不应全部采用演示稿式大字号，否则效率低。
- Dashboard、洞察报告、行动建议页可以保留这种“结论先行、证据随后”的报告感。
- 分析工作台应使用同一品牌色和组件语言，但降低字号、增强交互状态、增加列表和筛选密度。

## 2. 色彩令牌

### 品牌主色

| Token | Value | 用途 |
| --- | --- | --- |
| `--green-500` | `#B4D719` | 品牌主强调、正向状态、当前节点、核心结论 |
| `--green-300` | `#D9EC74` | 次级强调、辅助图表 |
| `--green-100` | `#ECF5B9` | 浅色强调背景、tint slide、轻提示 |
| `--teal-700` | `#3A534E` | 次级正文、深色信息层 |
| `--teal-900` | `#1E2F2B` | 深色页面背景、章节封面、强对比区域 |
| `--cream` | `#FCEDE0` | 报告主背景、深色模式文字、温暖底色 |
| `--ink` | `#181818` | 主文字、深色卡片、关键数值 |
| `--white` | `#FFFFFF` | 卡片、浅色内容容器 |

### 透明度体系

源页面大量使用 `ink` 与 `white` 的透明度阶梯，而不是引入额外灰色：

| Token | Value | 用途 |
| --- | --- | --- |
| `--ink-04` | `rgba(24,24,24,.04)` | 极轻底纹 |
| `--ink-06` | `rgba(24,24,24,.06)` | 卡片边框、条形图轨道 |
| `--ink-08` | `rgba(24,24,24,.08)` | 表格分割线 |
| `--ink-12` | `rgba(24,24,24,.12)` | 分割线 |
| `--ink-24` | `rgba(24,24,24,.24)` | 强边框 |
| `--ink-40` | `rgba(24,24,24,.40)` | 弱文本、页脚 |
| `--ink-60` | `rgba(24,24,24,.60)` | 次级正文、说明文字 |
| `--white-08` | `rgba(255,255,255,.08)` | 深色区块轻卡片 |
| `--white-12` | `rgba(255,255,255,.12)` | 深色分割线 |
| `--white-24` | `rgba(255,255,255,.24)` | 深色边框 |
| `--white-40` | `rgba(255,255,255,.40)` | 深色弱文本 |
| `--white-60` | `rgba(255,255,255,.60)` | 深色次级正文 |
| `--white-80` | `rgba(255,255,255,.80)` | 深色正文 |

### 风险色

源页面没有定义成 `:root` token，但大量内联使用：

| Value | 建议 Token | 用途 |
| --- | --- | --- |
| `#C75D5D` | `--danger-500` | Detractor、负向条形、警告标签 |
| `#9C3C3C` | `--danger-700` | 风险标题、严重问题 |
| `#FDE8E8` | `--danger-100` | 风险背景 |
| `#FFB7B7` | `--danger-300-dark` | 深色底上的风险文字 |
| `#FF8A8A` | `--danger-400-dark` | 深色底上的风险数值 |
| `#FFD96A` | `--warning-400` | 少量预警或特殊指标 |

## 3. 字体体系

源页面加载：

- Display：`Space Grotesk`
- Body：`Manrope`
- Chinese：`Noto Sans SC`
- Mono：`JetBrains Mono`

CSS Token：

```css
--font-display: 'Space Grotesk','Noto Sans SC',system-ui,sans-serif;
--font-body: 'Manrope','Noto Sans SC',system-ui,sans-serif;
--font-cjk: 'Noto Sans SC','Manrope',system-ui,sans-serif;
--font-mono: 'JetBrains Mono',ui-monospace,monospace;
```

设计特征：

- 英文标签使用大写、字距 `.12em` 到 `.24em`。
- 数字使用 `Space Grotesk` 或 `JetBrains Mono`，并启用 tabular numbers。
- 中文正文使用 `Noto Sans SC`，字号较大，行高偏松。

Web App 转译建议：

| 场景 | 源页面 | 系统前端建议 |
| --- | --- | --- |
| 报告封面 / 大屏洞察 | `96px-200px` | 保留巨型数字和标题 |
| 工作台页面标题 | `72px` | 降至 `28px-40px` |
| KPI 卡数字 | `64px-120px` | 降至 `28px-56px` |
| 表格 / 列表 | `22px-26px` | 降至 `13px-16px` |
| 标签 / eyebrow | `14px-18px` | 保留 uppercase 与字距，但缩小到 `11px-13px` |

## 4. 布局体系

源页面固定为 1920x1080：

```css
.slide {
  width: 1920px;
  height: 1080px;
  padding: 96px 120px 80px;
  display: flex;
  flex-direction: column;
}
```

核心间距：

- 水平页边距：`120px`
- 顶部：`96px`
- 底部：`80px`
- 标题间距：`48px`
- 区块间距：`40px`
- 项间距：`24px`

Web App 转译建议：

- 系统工作台不能固定 1920x1080，应使用响应式容器。
- 保留 `8px` 倍数节奏，系统级建议：
  - App padding：`16px-24px`
  - Panel padding：`12px-20px`
  - Panel gap：`12px-16px`
  - Dashboard/report 页面可使用 `32px-48px` 的更大间距。
- 演示稿的 `.slide.dark` 可转译为 Dashboard 中的“章节总结 / 管理层结论”深色块。

## 5. 组件原语

### Header Strip

用途：每页顶部的小型元信息条。

结构：

- 左侧：绿色点 + uppercase 页面主题。
- 右侧：页码或编号。
- 字体：`Manrope`，uppercase，字距 `.14em`。

系统前端转译：

- 用作 Panel header 的上层 metadata。
- 用于 Dashboard 卡片中的分析口径、月份、样本量。

### Eyebrow / Title / Lead

用途：结论先行的叙事层级。

- `.eyebrow`：主题标签。
- `.title`：核心观点，不是普通标题。
- `.lead` / `.body`：解释与证据。

系统前端转译：

- 每个分析节点顶部使用“结论标题 + 证据摘要”。
- 不要在每个普通组件里滥用大标题。

### KPI Card

源样式：

```css
.kpi-card {
  background: var(--white);
  border: 1px solid var(--ink-06);
  padding: 36px 40px;
  display: flex;
  flex-direction: column;
  gap: 12px;
  border-radius: 0;
}
.kpi-card.tint { background: var(--green-100); }
.kpi-card.ink { background: var(--ink); color: var(--cream); }
.kpi-card.green { background: var(--green-500); color: var(--teal-900); }
```

设计特征：

- 源页面卡片是直角，强调报告感与严肃感。
- 数据大、标签小、解释在下。
- 有 `default / tint / ink / green` 四种语义变体。

系统前端转译：

- Dashboard 可以保留接近直角或小圆角。
- 工作台建议使用 `8px-12px` 圆角，提升交互亲和度。
- 保留四种语义变体：
  - default：普通指标
  - tint：轻强调
  - ink：关键风险或反差结论
  - green：核心成功指标 / 当前选择

### Table

源样式：

- 宽度 100%，`border-collapse: collapse`
- 表头 uppercase、字距 `.12em`
- 行分割线为 `ink-08`
- 数字列用 mono 并右对齐

系统前端转译：

- 适合用于样本口径、分群指标、模型输出对比。
- 保留数字右对齐和 mono 字体。
- 工作台表格字号应压缩到 `13px-14px`。

### Bar Row

源样式：

- `grid-template-columns: 280px 1fr 120px`
- track 高度 `36px`
- fill 可用 `ink / green / muted / danger`

系统前端转译：

- 用于选项分布、问题负向率、贡献排名。
- 工作台中 track 高度降至 `8px-14px`。
- 报告/Dashboard 中可保留大条形。

### Quote

用途：用户原声、关键解释、案例证据。

源样式：

- 白底
- 左侧 `3px solid green`
- 大字号正文 + 小型来源

系统前端转译：

- 主观反馈证据卡应采用 Quote 结构。
- 左边框颜色表示语义：green 正向、ink 中性、danger 负向。

### Tag / Pill

用途：状态、主题、NPS 人群、风险标注。

变体：

- `green`：核心 / 正向 / 当前状态
- `ink`：强结论 / 反差
- `warn`：风险 / Detractor
- `muted`：普通标签

系统前端转译：

- 推荐用于 Pipeline 节点状态、LLM 标签、严重度、NPS 分群。
- 标签应保持紧凑，避免占据过多工作台空间。

### Section Cover

用途：章节切换、报告大段落转场。

设计特征：

- 深森林绿背景。
- Lime 网格背景。
- 巨型章节编号。
- Agenda 横排。

系统前端转译：

- 不适合普通工作台。
- 适合 Dashboard 的“管理层总结页”或自动生成报告的章节封面。

## 6. 对 NPS 系统前端的转译原则

### 应直接继承

- 颜色体系：Lime / Teal / Cream / Ink / Danger。
- 字体体系：Display / Body / CJK / Mono。
- 数据表达：KPI 卡、大数字、条形图、表格、标签。
- 结论先行：先给判断，再给证据和口径。
- 风险表达：红色只用于 Detractor、严重问题、负向贡献。

### 应谨慎转译

- 固定 1920x1080 slide 布局不能直接用于系统。
- 巨型字号不能用于工作台主流程。
- 直角卡片在报告页可用，交互系统建议小圆角。
- `Cream` 大面积背景有强报告感，系统工作台可改为浅绿灰或白底，Cream 用作重点区域。

### 不建议继承

- 大量内联样式。
- 依赖页码的演示稿结构。
- 纯视觉网格背景用于长期工作台。
- 每个区域都使用巨大标题和超宽留白。

## 7. 前端设计落地映射

| 源页面元素 | NPS 系统元素 |
| --- | --- |
| `.section-cover` | 自动报告章节封面 / Dashboard 分区封面 |
| `.strip` | Panel 元信息条 / 分析口径条 |
| `.eyebrow` | 模块标签 / 分析阶段标签 |
| `.title` | 管理层结论标题 / 报告页核心判断 |
| `.lead` | 结论解释 |
| `.kpi-card` | 指标卡 / 当前问题核心指标 |
| `table.data` | 样本结构 / 分群表现 / 模型结果表 |
| `.bar-row` | 选项分布 / 贡献排名 / 负向问题排行 |
| `.quote` | 用户原声证据 |
| `.tag` / `.pill` | 人群、严重度、Pipeline 状态、LLM 标签 |
| `.donut-legend` | NPS promoter/passive/detractor 结构 |

## 8. 建议新增设计令牌

为了支持系统前端，建议在 NPS 前端中定义一组从报告页转译后的 token：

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
  --nps-warning: #FFD96A;

  --nps-border-subtle: rgba(24,24,24,.08);
  --nps-border-strong: rgba(24,24,24,.24);
  --nps-text-muted: rgba(24,24,24,.60);
  --nps-text-faint: rgba(24,24,24,.40);

  --font-display: 'Space Grotesk','Noto Sans SC',system-ui,sans-serif;
  --font-body: 'Manrope','Noto Sans SC',system-ui,sans-serif;
  --font-cjk: 'Noto Sans SC','Manrope',system-ui,sans-serif;
  --font-mono: 'JetBrains Mono',ui-monospace,monospace;
}
```

## 9. 对当前浅色系统方案的修正

抽取该页面样式后，当前浅色模式前端方案应调整为：

- 背景从纯白工作台改为 **浅绿灰 / 白色组合**，避免过度奶油色。
- 左侧导航保持清爽，不复制报告封面的深色网格。
- 中间分析 Pipeline 使用 `strip + title + KPI + bar-row + quote` 的报告语法。
- 右侧 Harness 使用 `kpi-card.tint` 和 `quote` 变体表达 LLM 透明性和证据。
- Dashboard / 自动报告模块更强继承原页面：章节封面、大数字、深色结论块。
- 工作台主流程则采用压缩版组件，保证业务人员可持续操作。

