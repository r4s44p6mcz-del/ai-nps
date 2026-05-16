# AI Native NPS 问卷管理与分析系统设计

日期：2026-05-15

状态：设计已确认，待用户复核

## 1. 项目目标

本项目目标是建设一个严谨的 NPS 问卷管理、分析与洞察生成系统。系统不是简单的 Excel 分析脚本，也不是只展示分数的 Dashboard，而是面向分析团队、满意度团队、质量团队和业务线团队协作的 AI Native 分析工作台。

第一阶段聚焦“分析底座 + 可用工作台 MVP”，需要支持：

- 以 Excel 文件作为主要输入，兼容当前 `NPS—VOC -4月 - PNPS.xlsx` 中的 `90天NPS源数据` 与 `4月总体` 两个 sheet。
- 支持未来逐月导入，允许问题设计、字段、模块依赖、跳转关系、小模块结构发生变化。
- 使用 PostgreSQL 作为事实库、问卷结构库、AI Harness 账本和分析产物库。
- 使用 Python 实现传统统计、机器学习、因果分析、LLM 语义分析与问题卡片生成。
- 使用 dbt 作为独立离线分析项目，不作为在线分析主干。
- 前端必须提供 UI，支持问卷结构展示、逐级分析、模型工具调用、证据查看、问题卡片和 Dashboard。
- 主观题必须经过 LLM 结构化分析，并且 LLM 的 Prompt、模型、上下文、并发、输入输出和人工干预必须透明可追溯。

## 2. 设计原则

### 2.1 NPS 是管理系统，不只是分数

系统遵循 NPS 最佳实践：NPS 分数本身只是入口，真正价值来自反馈学习、问题定位、证据验证、改进动作和长期追踪。系统需要区分 Relationship NPS、Experience NPS、属性满意度评分等不同测量口径，避免把所有 0-10 评分都混称为 NPS。

参考：

- Bain: [Introducing the Net Promoter System](https://www.bain.com/insights/introducing-the-net-promoter-system-loyalty-insights/)
- Bain: [Three Types of Net Promoter Scores](https://nps.bain.com/about/three-types-of-net-promoter-scores/)
- Medallia: [Closed-Loop Feedback Framework](https://www.medallia.com/blog/closed-loop-feedback-program-try-this-framework/)

### 2.2 数据库只存事实、结构、运行产物，不固化分析逻辑

PostgreSQL 存储：

- 原始 Excel 行列与导入批次。
- 问卷结构、题目节点、选项、条件分支、递进关系。
- 标准化作答事实。
- LLM 调用记录、Prompt、模型、输入输出、解析结果。
- 传统模型运行结果、证据项、问题候选、问题卡片、KPI 观测。

分析逻辑由 Python 代码、模型配置、Prompt 模板和 Pipeline 定义实现。

### 2.3 树状问卷结构 + 链式分析主线 + 图状影响关系

系统不能只把问卷当作字段列表。它需要同时支持三种结构：

- 树状结构：表达真实问卷层级、模块、题目、选项、分支与递进关系。
- 链式结构：表达 NPS 调研结果逐级展开的分析主线。
- 图状结构：表达问题、模块、主题、证据、模型结果、总体评分之间的贡献、关联、支持、反驳、继承、拆分和合并关系。

## 3. 总体架构

系统分为七层：

1. Excel 导入层
2. 问卷结构自动识别层
3. PostgreSQL 事实与结构层
4. 分析语义层 / 关系图层
5. Python + LLM 分析层
6. 前端工作台 / Dashboard
7. dbt 离线分析项目

### 3.1 Excel 导入层

目标是无损导入，不在导入阶段丢弃原始信息。

导入层需要保存：

- 文件信息、文件 hash、导入批次、来源说明。
- sheet 名称、行数、列数、sheet hash。
- 原始列名、列序、推断类型、样例值。
- 每一行原始 JSONB。

当前已知输入：

- `90天NPS源数据`：多月份滚动数据，含 `SourceID`。
- `4月总体`：2026 年 4 月子集，不含 `SourceID`。

系统必须支持两个 sheet 字段不完全一致的情况，并且未来月度 Excel 字段增减不应破坏导入。

### 3.2 问卷结构自动识别层

问卷结构识别必须全自动完成，但结果必须可审计、可回放、可修正。

识别机制：

- 规则层：根据字段名、空值模式、取值分布、0-10 评分、枚举值、多选值、文本长度等推断题型和候选关系。
- LLM 层：判断模块归属、题目语义、父子关系、条件分支、递进关系、结果评测关系、跨月同义/继承/拆分/合并关系。
- 质量层：为每个结构判断记录置信度、证据、规则 trace、LLM trace 和人工修正记录。

自动生成：

- `survey_version`
- `question_node`
- `question_option`
- `question_edge`
- `column_mapping`
- 跨月题目映射关系

### 3.3 PostgreSQL 事实与结构层

PostgreSQL 是主系统底座，承载原始数据、问卷事实、分析语义、LLM Harness、模型结果和问题卡片。

### 3.4 分析语义层 / 关系图层

这是系统的核心抽象层。它不是 dbt marts，也不是 Excel 宽表，而是前端、Python、LLM 和 dbt 可以共同依赖的统一分析对象模型。

核心思想：

- 任何可分析对象都可以成为节点。
- 任何分析关系都可以成为边。
- 节点和边都可以追溯到来源、方法、运行批次、置信度和证据。

### 3.5 Python + LLM 分析层

Python 负责：

- 基础测量：NPS、均值、低分率、高分率、选择率、置信区间、Bootstrap。
- 分群对比：车型、月份、门店、用户阶段、题目路径等。
- 驱动分析：相关、回归、正则化回归、树模型、SHAP/Shapley、共线性诊断。
- 因果/准因果分析：倾向评分、DML、因果森林、分层处理效应等。
- LLM 语义结构化：主题、子主题、情绪、严重度、归因、用户诉求、证据片段。
- 跨月主题漂移与新问题发现。
- 多证据融合与问题卡片生成。

### 3.6 前端工作台 / Dashboard

前端不是简单汇总页，而是沿 NPS 分析主线逐级展开的工作台。

必须支持：

- 月份视图。
- 问卷路径视图。
- 模块视图。
- 问题节点视图。
- 嵌入式分析工具面板。
- LLM Harness 可观察界面。
- 证据矩阵。
- 问题候选与问题卡片。
- 跨月视图。
- KPI/指标体系视图。

### 3.7 dbt 离线分析项目

dbt 单独建立项目，例如 `dbt_nps/`。

dbt 的定位：

- 离线分析工具。
- 数据质量测试。
- 指标口径校验。
- 离线 marts。
- 分析团队专题分析。
- 可选地将结果回写 PG。

dbt 不作为前端在线 Pipeline 的强依赖，也不作为分析套件的唯一输入层。

## 4. 问卷层级展示

问卷展示页必须与真实问卷层级一致，而不是按 Excel 字段顺序展示。

以“续航补能”为例：

```mermaid
flowchart TD
  A["总体体验评分"] -->|"9-10"| B["总体推荐原因"]
  A -->|"0-8"| C["总体改进方向"]
  C -->|"选择 产品体验"| D["产品体验评分"]
  D -->|"9-10"| E["产品体验推荐原因"]
  D -->|"0-8"| F["产品体验改进方向"]
  F -->|"选择 续航补能"| G["续航补能评分"]
  G --> H["续航补能判断依据"]
  G -->|"0-8"| I["续航补能不满意原因"]
  I --> J["主观反馈拆解"]
  J --> K["问题标签 / 情绪 / 严重度 / 归因"]
  K --> L["结果评测"]
```

该页面的数据来源：

- `core.question_node`
- `core.question_edge`
- `core.question_option`
- `core.column_mapping`
- `core.response_node_state`
- `semantic.analysis_node`
- `semantic.analysis_edge`

## 5. NPS 分析 Pipeline

本项目中的 Pipeline 指 NPS 调研结果逐级展开的分析过程，不是单纯数据处理流程。

主线为：

```text
月份
-> 模块
-> 问题
-> 评分 / 选项 / 主观文本
-> 问题信号
-> 模块影响 / 贡献
-> 总体体验 / 总体推荐影响 / 贡献
-> 证据矩阵
-> 问题候选
-> 可执行问题卡片
-> KPI / 跨月跟踪
```

每个节点可以调用嵌入式分析工具，例如统计、分群、驱动模型、因果模型、LLM 语义分析、主题漂移、证据融合、问题卡片生成和行动可执行性审查。

续航补能分析流程：

```mermaid
flowchart TD
  A["2026-04 月份"] --> B["问卷结构树"]
  B --> C["产品体验模块"]
  C --> D["产品体验改进方向"]
  D -->|"选择 续航补能"| E["续航补能评分"]
  E --> F["评分分布 / 低分率"]
  E --> G["续航补能不满意原因"]
  G --> H["选项选择率 / 共选关系"]
  G --> I["主观反馈文本"]
  I --> J["LLM 主题 / 情绪 / 严重度 / 归因"]
  F --> K["问题信号"]
  H --> K
  J --> K
  K --> L["模块影响 / 贡献"]
  L --> M["总体体验 / 推荐影响"]
  M --> N["证据矩阵"]
  N --> O["问题候选"]
  O --> P["可执行问题卡片"]
  P --> Q["KPI / 跨月跟踪"]
```

## 6. 嵌入式分析套件

分析套件不是独立分类汇总页，而是嵌入 Pipeline 的工具集合。

每个工具必须声明：

- 输入对象：`analysis_subject + answer_bundle + context`
- 适用节点类型
- 所需数据
- 模型/算法
- 输出 schema
- 证据类型
- 是否可进入问题卡片
- 是否可进入 KPI
- 不适用边界

典型工具：

- `MetricTool`：均值、分布、低分率、高分率、NPS / NPS-like 指标。
- `SegmentCompareTool`：车型、月份、门店、用户阶段等分群对比。
- `OptionCooccurrenceTool`：选项共选关系。
- `TextSemanticTool`：主观文本 LLM 拆解。
- `DriverModelTool`：模块/问题对总体体验或总体推荐的贡献。
- `CausalTool`：控制混杂变量后的影响估计。
- `ThemeDriftTool`：跨月主题变化。
- `CollinearityDiagnosticTool`：相关矩阵、VIF、特征稳定性。
- `EvidenceSynthesisTool`：多证据融合。
- `IssueCardTool`：问题卡片生成。
- `ActionabilityReviewTool`：审查建议是否具体、可验证、非空泛。

## 7. LLM Pipeline 与 Harness

LLM 分析遵循渐进暴露原则，默认不把整月所有数据一次性输入模型。

默认调用单元：

```text
月份 × sheet/问卷版本 × 主观题 × 可选分群
```

示例：

- `2026-04 / 4月总体 / 产品体验改进原因`
- `2026-04 / 4月总体 / 续航补能开放反馈`
- `2026-05 / 90天NPS源数据 / 售后服务改进原因`

每个 LLM 调用必须记录：

- 输入数据范围。
- 样本数量。
- 字段清单。
- 题目上下文。
- 上游筛选条件。
- Prompt 模板与最终 Prompt。
- 模型资源，例如 DeepSeek v4。
- 参数、并发量、批大小、重试策略。
- 原始输入摘要与完整输入引用。
- 原始输出。
- 解析结果。
- 质量检查结果。
- 人工干预记录。

LLM 可介入位置：

- 问卷结构识别。
- 跨月题目映射。
- 主观题语义结构化。
- 新主题发现。
- 低频高风险问题识别。
- 传统模型结果解释。
- 问题卡片生成。
- 行动可执行性审查。
- 结论证据一致性审查。

LLM 输出结构至少包括：

- `theme`
- `subtheme`
- `affected_object`
- `journey_stage`
- `sentiment`
- `severity`
- `user_need`
- `evidence_span`
- `suggested_action_seed`
- `confidence`
- `taxonomy_status`
- `model_id`
- `prompt_version`
- `run_id`

## 8. 传统模型与 LLM 融合

系统采用“传统模型量化影响，LLM 解释语义和行动结构”的融合方式。

同一结论需要多证据互相证明：

- 描述统计证据。
- 分群对比证据。
- 相关/回归证据。
- 驱动模型证据。
- 因果/准因果证据。
- LLM 语义证据。
- 原声证据。
- 跨月趋势证据。

以“续航补能是否影响总体推荐”为例：

- SQL/统计：选择续航补能改进方向的人群总体推荐、产品体验评分是否更低。
- 回归/驱动：续航补能评分对总体推荐和产品体验的贡献。
- 因果/准因果：控制车型、月份、门店、用户阶段后影响是否仍稳定。
- LLM：低分用户文本是否集中于高速续航衰减、补能效率、补能焦虑、表显偏差等主题。
- 跨月：这些主题是否上升，是否伴随评分变化。
- 问题卡片：能否形成明确人群、场景、机制、动作和验证指标。

## 9. 分析语义层与关系图

### 9.1 `semantic.analysis_node`

统一表示所有可分析对象。

节点类型：

- `period`：月份/数据窗口。
- `module`：产品、销售、交付、售后、品牌等。
- `question`：题目节点。
- `answer_bundle`：某题的评分/选项/文本组合。
- `metric`：均值、低分率、选择率、主题占比等。
- `theme`：LLM 主题/子主题。
- `issue_candidate`：问题候选。
- `issue_card`：问题卡片。
- `kpi`：长期跟踪指标。
- `model_result`：模型结果。
- `evidence`：证据项。

建议字段：

- `node_id`
- `node_type`
- `natural_key`
- `display_name`
- `period_id`
- `survey_version_id`
- `question_node_id`
- `payload_json`
- `created_by_run_id`
- `confidence`
- `status`

### 9.2 `semantic.analysis_edge`

统一表示节点间关系。

边类型：

- `parent_child`：层级展开。
- `branch_condition`：条件分支。
- `next_step`：分析流程下一步。
- `derived_from`：由哪些数据/证据产生。
- `contributes_to`：对上层模块/总体的贡献。
- `associated_with`：横向关联。
- `co_occurs_with`：选项或主题共现。
- `validates`：证据支持。
- `contradicts`：证据反驳。
- `same_as`：跨月同义。
- `split_from`：从历史问题/主题拆分。
- `merged_into`：合并到新问题/主题。
- `tracks`：问题卡片进入 KPI 跟踪。

建议字段：

- `edge_id`
- `source_node_id`
- `target_node_id`
- `edge_type`
- `weight`
- `confidence`
- `method`
- `run_id`
- `evidence_summary`
- `valid_from_period`
- `valid_to_period`
- `payload_json`

该结构支持：

- 从总体向下诊断。
- 从问题向上回溯贡献。
- 同层横向展开。
- 主题共现与问题关联。
- 跨月同义、继承、拆分、合并。
- 证据支持与证据反驳。

## 10. 数据库 schema 建议

### 10.1 `raw`

- `raw.import_file`
- `raw.import_sheet`
- `raw.excel_column`
- `raw.excel_row`

### 10.2 `core`

- `core.survey_version`
- `core.question_node`
- `core.question_option`
- `core.question_edge`
- `core.column_mapping`
- `core.respondent`
- `core.response`
- `core.answer_score`
- `core.answer_choice`
- `core.answer_text`
- `core.response_node_state`

### 10.3 `semantic`

- `semantic.analysis_period`
- `semantic.analysis_subject`
- `semantic.answer_bundle`
- `semantic.metric_definition`
- `semantic.analysis_node`
- `semantic.analysis_edge`

### 10.4 `ai`

- `ai.model_registry`
- `ai.prompt_template`
- `ai.pipeline_definition`
- `ai.pipeline_node_definition`
- `ai.pipeline_run`
- `ai.pipeline_node_run`
- `ai.llm_task`
- `ai.llm_raw_output`
- `ai.semantic_extraction`
- `ai.prompt_revision`
- `ai.human_override`

### 10.5 `analytics`

- `analytics.metric_result`
- `analytics.segment_comparison_result`
- `analytics.driver_model_result`
- `analytics.causal_model_result`
- `analytics.shap_result`
- `analytics.collinearity_diagnostic`
- `analytics.theme_drift_result`
- `analytics.evidence_item`
- `analytics.issue_candidate`
- `analytics.issue_card`
- `analytics.issue_card_evidence`
- `analytics.kpi_definition`
- `analytics.kpi_observation`

## 11. 前端工作台

### 11.1 角色

- 分析团队：配置 Pipeline、Prompt、模型、工具、口径和分析模板。
- 满意度团队：运营月度导入、运行分析、审阅结果、发布 Dashboard。
- 业务团队：查看结果、下钻证据、查看原声、使用问题卡片和导出。

### 11.2 页面

- 数据导入页。
- 问卷结构页。
- 月份视图。
- 模块视图。
- 问题节点视图。
- 分析 Pipeline 视图。
- 嵌入式工具面板。
- LLM Harness 透明化视图。
- 证据矩阵视图。
- 问题候选视图。
- 问题卡片视图。
- 跨月对比视图。
- KPI/指标体系视图。
- Prompt / 模型配置页。

### 11.3 证据矩阵

每个结论都应展示证据矩阵：

| 证据类型 | 支持状态 | 说明 |
| --- | --- | --- |
| 描述统计 | 支持 / 部分支持 / 不支持 / 待验证 | 样本、差异、置信区间 |
| 分群对比 | 支持 / 部分支持 / 不支持 / 待验证 | 车型、月份、人群差异 |
| 回归/驱动 | 支持 / 部分支持 / 不支持 / 待验证 | 贡献度、稳定性、共线性 |
| 因果/准因果 | 支持 / 部分支持 / 不支持 / 待验证 | 混杂控制、样本限制 |
| LLM 语义 | 支持 / 部分支持 / 不支持 / 待验证 | 主题、严重度、原声 |
| 跨月趋势 | 支持 / 部分支持 / 不支持 / 待验证 | 趋势、漂移、映射关系 |

## 12. 问题卡片

问题卡片是分析输出的最小业务单元，不是任务派发单。

每张问题卡片必须包含：

- 问题定义。
- 影响人群。
- 影响范围。
- 所属模块。
- 关联问题节点。
- 证据链。
- 可能机制。
- 建议动作。
- 验证指标。
- 风险/置信度。
- 样例原声。
- 适用专业域。
- 跨月跟踪状态。

系统必须避免生成“提升体验”“优化服务”“加强沟通”这类空泛建议。行动建议应尽量具备：

- 明确对象。
- 明确场景。
- 明确人群。
- 明确动作。
- 明确验证指标。
- 明确不确定性。

## 13. KPI 与跨月对比

跨月对比不能只依赖字段同名。

系统需要识别：

- 同义题。
- 继承题。
- 拆分题。
- 合并题。
- 新增题。
- 停用题。
- 主题漂移。

KPI 可以来自：

- 稳定评分题。
- 稳定模块。
- 稳定主题。
- 长期问题卡片。
- 高风险低频问题。
- 业务专项指标。

KPI 必须能追溯：

- 对应问卷版本。
- 对应题目映射。
- 对应计算口径。
- 对应模型版本。
- 对应 LLM taxonomy 版本。

## 14. dbt 离线项目

建议目录：

```text
dbt_nps/
```

建议模型：

- `stg_raw_import_file`
- `stg_raw_excel_row`
- `stg_core_question_node`
- `stg_core_response`
- `int_answer_long`
- `int_survey_path`
- `int_questionnaire_evolution`
- `int_semantic_theme_metrics`
- `mart_monthly_nps_overview`
- `mart_survey_structure_quality`
- `mart_questionnaire_evolution`
- `mart_semantic_theme_metrics`
- `mart_issue_card_tracking`
- `mart_model_evidence_matrix`

dbt 负责：

- 离线数据质量测试。
- 指标口径校验。
- 数据血缘文档。
- 分析团队专题 marts。
- Dashboard 辅助数据集。

dbt 不负责：

- 在线 Pipeline 调度。
- LLM 调用。
- 高级模型训练。
- 前端交互状态。

## 15. 第一阶段验收标准

第一阶段必须验收以下能力：

1. Excel 完整导入：当前两个 sheet 可无损导入，字段增减不破坏导入。
2. 问卷结构自动识别：自动识别题目、模块、题型、选项、分支、递进和跨月映射。
3. 问卷层级展示：前端按真实问卷路径展示，例如总体体验到产品体验再到续航补能。
4. 分析 Pipeline 展开：按 `月份 -> 模块 -> 问题 -> 评分/选项/文本 -> 问题 -> 模块贡献 -> 总体贡献` 展开。
5. 嵌入式工具套件：在问题节点上可运行统计、分群、驱动、因果、LLM、主题漂移和证据融合工具。
6. LLM 可观察可干预：每次 LLM 调用可查看 Prompt、模型、上下文、输入范围、并发、原始输出和解析结果。
7. 证据矩阵：每个结论展示统计、模型、LLM、原声和跨月证据是否支持。
8. 问题卡片：每个问题候选可生成标准化、可执行的问题卡片。
9. 跨月对比：支持同义、继承、拆分、合并关系，支持稳定指标跨月对比。
10. dbt 离线项目：存在独立 dbt project，可读取 PG 并生成离线 marts、测试和文档。

## 16. 非目标

第一阶段不做：

- 完整企业级任务派发系统。
- 完整组织协同流转。
- 实时问卷流式导入。
- 完整权限审计平台。
- 模型市场。
- 高层 PPT 自动生成闭环。

这些能力可以作为后续阶段扩展，但不应挤占第一阶段的分析底座和方法论落地。

## 17. 待实施前确认事项

进入实施计划前，需要确认：

- PostgreSQL 连接方式、库名、schema 权限。
- DeepSeek v4 或其他模型的调用方式、密钥和并发限制。
- 前端技术栈选择。
- 是否允许引入任务队列。
- 当前 Excel 文件的落盘路径和未来月度文件命名规范。
- LLM 输出 JSON schema 的第一版字段。
- 续航补能专项作为第一条端到端样例是否作为 MVP 验收主线。
