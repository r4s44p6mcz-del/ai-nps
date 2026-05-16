# AI Native NPS 系统产品逻辑设计

日期：2026-05-16  
状态：草案，待用户复核  
来源：基于 V2/V3 可视化草图、当前数据库设计、4 月 Excel 初始化结果、既有分析复盘结果整理

## 1. 设计修正结论

上一版原型的问题是把 `Dashboard`、`问卷结构`、`LLM Harness`、`证据矩阵`、`问题卡片` 等名词平铺成页面模块。这种设计看起来像系统，但没有充分表达 NPS 分析过程中的内在依赖。

新的设计结论是：

```text
页面不是功能模块集合，而是 NPS 分析对象的投影。
```

用户每一次操作都应该改变一个明确对象：

- `scope`：月份、问卷版本、车型、人群、渠道、样本窗口。
- `survey_path`：从总体体验到模块、问题、选项、主观题的真实问卷路径。
- `question_node`：某个评分题、选择题、主观题或问题组。
- `answer_bundle`：同一问题节点下的评分、选项、主观文本、触达/未答状态。
- `model_run`：统计、分群、驱动、因果、LLM、证据合成等运行结果。
- `evidence_set`：支持、反驳、待验证证据集合。
- `issue_card`：可被业务理解和验证的问题定义。
- `kpi_observation`：跨月跟踪和闭环复盘指标。

## 2. NPS 管理闭环

系统应按 NPS 管理闭环组织，而不是按工具名称组织。

```text
Listen
-> Understand
-> Decide
-> Learn
```

### 2.1 Listen：测量事实

目标是确保数据和问卷结构可信。

系统需要回答：

- 本月导入了哪些 Excel 文件、sheet、行列、hash？
- 当前分析范围包含多少答卷、多少有效样本？
- 问卷版本是什么？
- 题目节点、选项、条件分支、递进关系是否识别完整？
- 不同月份题目是否发生重命名、拆分、合并、继承？
- 是否存在字段缺失、触达异常、跳题异常？

主要数据对象：

- `raw.import_file`
- `raw.import_sheet`
- `raw.excel_row`
- `raw.excel_column`
- `core.survey_version`
- `core.question_node`
- `core.question_edge`
- `core.question_option`
- `core.column_mapping`
- `core.response_node_state`

### 2.2 Understand：体验诊断

目标是从总体推荐逐级展开到模块、问题、评分、选项和主观反馈。

系统需要回答：

- 总体推荐/NPS 发生了什么变化？
- 哪些模块表现较弱？
- 某个模块下有哪些问题节点？
- 每个问题节点的评分分布、低分率、高分率、均值、置信区间如何？
- 哪些选项被高频选择？选项之间如何共现？
- 哪些主观文本主题集中出现？
- 不同车型、渠道、人群、月份之间是否存在差异？

主要数据对象：

- `core.response`
- `core.answer_score`
- `core.answer_choice`
- `core.answer_text`
- `semantic.analysis_subject`
- `semantic.answer_bundle`
- `analytics.metric_result`
- `analytics.segment_comparison_result`
- `ai.semantic_extraction`

### 2.3 Decide：影响归因与证据合成

目标是把体验信号转化为可审计的问题判断，而不是直接把分数或 LLM 标签当结论。

系统需要回答：

- 该问题是否表现差？
- 该问题是否与总体推荐、总体体验、模块体验相关？
- 该问题在多变量模型中贡献是否稳定？
- 该问题是否只在特定车型/渠道/人群中集中？
- LLM 主题是否与评分和选项证据相互支持？
- 是否存在反例或证据冲突？
- 结论置信度是什么？哪些地方仍需验证？

主要数据对象：

- `analytics.driver_model_result`
- `analytics.causal_model_result`
- `analytics.shap_result`
- `analytics.collinearity_diagnostic`
- `analytics.evidence_item`
- `analytics.issue_candidate`
- `semantic.analysis_node`
- `semantic.analysis_edge`

### 2.4 Learn：闭环学习与跨月追踪

目标是让分析进入组织学习和持续改善，而不是停留在一次性报告。

系统需要回答：

- 哪些问题已经沉淀为问题卡片？
- 每张问题卡片的验证指标是什么？
- 下月是否改善、复发、扩散或转移？
- 主观反馈主题是否漂移？
- 问卷题目是否需要调整？
- 哪些模型或 LLM 输出被人工覆写，原因是什么？

主要数据对象：

- `analytics.issue_card`
- `analytics.issue_card_evidence`
- `analytics.kpi_definition`
- `analytics.kpi_observation`
- `analytics.theme_drift_result`
- `ai.human_override`
- `ai.prompt_revision`

## 3. 产品主结构

系统一级结构不应把 Harness 当成页面。建议一级结构如下：

1. `分析工作台`
2. `问卷治理`
3. `问题组合`
4. `闭环追踪`
5. `审计账本`

### 3.1 分析工作台

这是系统主入口。

核心路径：

```text
scope
-> survey_path
-> question_node / question_group
-> answer_bundle
-> analysis_tools
-> evidence_set
-> issue_candidate
-> issue_card / kpi
```

主要区域：

- Scope 选择条：月份、sheet、车型、人群、模块、样本窗口。
- 对象状态条：当前正在分析的月份、模块、问题、bundle、证据、产物。
- 问卷路径与触达：展示真实跳题路径和每一步触达样本。
- 问题节点集合：展示当前模块下所有问题，而不是只展示续航补能。
- 适用分析工具：根据当前对象和数据可用性自动展示可运行工具。
- 证据到问题：按统计、路径、模型、LLM、合成五类组织证据。
- 当前节点 Inspector：展示选中节点的数据、上游、下游、运行、审计信息。

### 3.2 问卷治理

目标是保证测量有效性。

功能：

- 展示真实问卷树。
- 展示每个题目节点的题型、模块、来源列、置信度。
- 展示条件分支，例如 `总体评分 0-8 -> 总体改进方向`。
- 展示跨月题目演进：同义、继承、拆分、合并、新增、删除。
- 支持人工修正题型、模块归属、边关系和跨月映射。
- 保存所有修正为 `human_override`，不覆盖原始推断。

该页面服务满意度团队和分析团队，不是普通报表页。

### 3.3 问题组合

目标是管理问题候选，而不是直接展示单点结论。

功能：

- 展示所有 issue candidate。
- 按模块、专业域、证据强度、影响范围、跨月趋势筛选。
- 查看每个问题的证据矩阵。
- 将多个相似问题合并，或将过宽问题拆分。
- 将稳定问题沉淀为 issue card。
- 标记问题状态：新发现、待验证、已确认、观察中、改善中、复发。

### 3.4 闭环追踪

目标是让问题进入跨月学习。

功能：

- 绑定问题卡片到 KPI。
- 展示跨月趋势、主题漂移、复发信号。
- 展示问题是否改善、扩散、转移或被问卷设计变化影响。
- 支持月度复盘视图。

### 3.5 审计账本

目标是让系统可复现、可追责、可干预。

它不是日常主页面，但必须存在。

功能：

- 数据导入账本。
- 模型资源账本。
- Prompt 模板和修订记录。
- Pipeline run / node run。
- LLM task / raw input / raw output / parsed output。
- 人工覆写记录。
- 评测与抽检记录。

## 4. Harness 的定位

Harness 是横切机制，不是一级页面，也不是一个展示卡片。

每一个模型或 LLM 介入节点都必须能打开 Harness 抽屉。

### 4.1 Harness 抽屉内容

对任意分析节点，Harness 抽屉至少展示：

- 当前分析对象：scope、question_node、answer_bundle。
- 模型/工具类型：Metric、Segment、Driver、Causal、LLM Text、Evidence Synthesis。
- 输入上下文：月份、sheet、分群、字段、样本数、过滤条件。
- Prompt：模板、变量、最终 prompt。
- 模型资源：provider、model、base url、参数、并发、批量大小。
- 原始输入和原始输出。
- 解析结果和 schema 校验结果。
- 运行状态、耗时、错误、重试。
- 人工覆写和评测记录。

### 4.2 Harness 干预点

用户可以：

- 查看 prompt。
- 修改 prompt。
- 切换模型。
- 调整 batch size / concurrency。
- 调整输入范围。
- 重跑单个问题的 LLM 任务。
- 抽样评测结果。
- 对解析结果进行人工覆写。

### 4.3 渐进暴露原则

LLM 不应一次吃掉整个月所有文本。

默认调用单元：

```text
月份 × 问卷版本/sheet × 主观题 × 可选分群
```

例如：

```text
2026-04 × 4月总体 × 续航补能不满意原因 × 阿维塔12
```

这保证：

- 上下文可控。
- 成本可控。
- 输出可审计。
- 错误影响范围可控。
- 结果可分题、分月、分群复跑。

## 5. 分析工具作为嵌入式节点

分析工具不是独立菜单，而是根据当前对象自动出现。

### 5.1 Metric Tool

输入：

- `answer_bundle.score`

输出：

- n
- mean
- distribution
- top-box
- low-box
- NPS 或 NPS-like
- confidence interval
- small sample warning

证据类型：`metric`

### 5.2 Path Tool

输入：

- `survey_path`
- `response_node_state`

输出：

- path reach rate
- branch conversion
- unanswered rate
- drop-off
- trigger condition evidence

证据类型：`path`

### 5.3 Segment Tool

输入：

- `answer_bundle`
- respondent / response attributes

输出：

- 车型差异
- 渠道差异
- 门店/区域差异
- 月份差异
- effect size
- small sample warning

证据类型：`segment`

### 5.4 Driver Tool

输入：

- 模块/问题评分
- 总体推荐/总体体验
- 控制变量

输出：

- Pearson / Spearman
- regression coefficient
- regularized model
- SHAP / Shapley
- bootstrap stability
- collinearity diagnostics

证据类型：`driver`

### 5.5 Text Semantic Tool

输入：

- `answer_text`
- question context
- survey path context

输出：

- theme
- subtheme
- sentiment
- severity
- affected object
- journey stage
- user need
- evidence span
- suggested action seed
- confidence
- taxonomy status

证据类型：`llm_semantic`

### 5.6 Evidence Synthesis Tool

输入：

- metric evidence
- path evidence
- segment evidence
- driver evidence
- llm semantic evidence

输出：

- support / partial support / contradict / pending
- confidence
- issue candidate
- missing evidence
- recommended next analysis

证据类型：`evidence_synthesis`

## 6. 不同岗位视图

岗位不是完全不同页面，而是同一分析对象的不同视图密度。

### 6.1 决策层

关注：

- 本月整体变化。
- 高优先级问题组合。
- 跨月恶化/改善。
- 资源投入建议。
- 结论风险。

不默认展示：

- 原始 prompt。
- 原始模型输出。
- 细粒度字段映射。

### 6.2 分析团队

关注：

- 样本口径。
- 模型稳定性。
- 证据冲突。
- 反例。
- 可复现底稿。
- 导出和重跑。

### 6.3 满意度团队

关注：

- 问卷结构。
- 题目跳转。
- 题型和口径。
- 跨月题目演进。
- 问卷质量问题。

### 6.4 业务线/质量团队

关注：

- 问题发生场景。
- 影响人群。
- 用户原声。
- 可改善线索。
- 专业域动作建议。
- 验证指标。

## 7. 核心交互状态机

### 7.1 选择 scope

用户动作：

```text
选择月份 / sheet / 车型 / 人群 / 模块
```

系统动作：

- 查询可用 survey_version。
- 建立 response filter。
- 计算当前样本量和有效题目数。
- 刷新问卷路径和模块问题集合。

### 7.2 选择 question node

用户动作：

```text
点击模块下某个问题节点
```

系统动作：

- 查询题目上游路径。
- 查询下游题目。
- 生成 answer_bundle。
- 展示触达、未答、评分、选项、文本。
- 判断哪些分析工具可运行。

### 7.3 运行分析节点

用户动作：

```text
运行 Metric / Segment / Driver / Text Semantic / Evidence Synthesis
```

系统动作：

- 创建 pipeline_run 或 node_run。
- 创建 model/llm task。
- 保存输入 scope。
- 保存输出结果。
- 生成 evidence_item。

### 7.4 审阅证据

用户动作：

```text
查看证据矩阵，接受/标记/要求补证
```

系统动作：

- 更新 evidence status。
- 记录人工判断。
- 推荐下一步分析。

### 7.5 沉淀问题卡片

用户动作：

```text
将 issue candidate 转为 issue card
```

系统动作：

- 固化问题定义。
- 绑定证据。
- 生成专业域动作建议。
- 绑定 KPI。
- 进入跨月追踪。

## 8. 页面/API 映射

| 页面能力 | 用户动作 | 后端对象/API | 输出产物 |
|---|---|---|---|
| 分析 Scope 选择 | 选择月份、sheet、车型、模块、人群 | `analysis_period`, `survey_version`, response filter | 可复现样本范围 |
| 问卷结构治理 | 查看/修正题型、父子、跳转、跨月映射 | `question_node`, `question_edge`, `human_override` | 稳定问卷树 |
| 问题节点分析 | 点击问题，查看评分、选项、文本 | `answer_bundle`, `metric_result`, `semantic_extraction` | 问题级证据底稿 |
| 模型/LLM 运行 | 选择工具、编辑 Prompt/参数、重跑 | `pipeline_run`, `llm_task`, `model_registry` | 可审计运行结果 |
| 证据合成 | 审阅支持/反驳/待验证证据 | `evidence_item`, `analysis_edge` | 问题候选与置信度 |
| 闭环沉淀 | 确认问题卡片、绑定 KPI、跨月观察 | `issue_card`, `kpi_observation`, `theme_drift_result` | 可跟踪改善主题 |

## 9. MVP API 与数据契约

下一阶段前端不应继续依赖 `/demo/path` 或 `/demo/endurance`。API 必须围绕通用分析对象设计。

### 9.1 Scope API

```text
GET /api/scopes
GET /api/scopes/{scope_id}/summary
```

返回：

- 可用月份。
- 可用 sheet / survey version。
- 当前 scope 样本量。
- 当前 scope 可用模块。
- 当前 scope 数据质量提示。

示例对象：

```json
{
  "scope_id": "2026-04:4月总体:all",
  "period_key": "2026-04",
  "sheet_name": "4月总体",
  "survey_version_id": "...",
  "response_count": 324,
  "module_count": 6,
  "question_count": 71
}
```

### 9.2 Survey Structure API

```text
GET /api/scopes/{scope_id}/survey-tree
GET /api/scopes/{scope_id}/modules
GET /api/scopes/{scope_id}/modules/{module_key}/questions
```

返回：

- 问卷树。
- 条件分支。
- 模块列表。
- 模块下题目节点。
- 每个题目的题型、source column、触达样本、是否有评分/选项/文本。

### 9.3 Answer Bundle API

```text
GET /api/scopes/{scope_id}/questions/{question_id}/bundle
```

返回：

- `question_node`
- 上游路径。
- 下游节点。
- 评分事实。
- 选项事实。
- 主观文本事实。
- 触达/未答/跳出状态。
- 可用分析工具。

这是分析工作台的核心 API。

### 9.4 Analysis Run API

```text
POST /api/analysis-runs
GET /api/analysis-runs/{run_id}
```

输入：

- scope。
- question / module / issue subject。
- tool key。
- 参数。
- 是否使用缓存。

输出：

- run 状态。
- metric / segment / path / driver / llm / evidence result。
- evidence items。
- Harness trace。

### 9.5 Harness Trace API

```text
GET /api/analysis-runs/{run_id}/harness
GET /api/llm-tasks/{task_id}
POST /api/llm-tasks/{task_id}/rerun
```

返回：

- Prompt 模板。
- 最终 Prompt。
- 模型资源。
- 输入上下文。
- 原始输入。
- 原始输出。
- 解析输出。
- schema 校验。
- 人工覆写。
- 评测记录。

Harness API 被工作台 Inspector 调用，不作为一级业务入口。

### 9.6 Evidence / Issue API

```text
GET /api/scopes/{scope_id}/evidence
GET /api/issues
POST /api/issues
GET /api/issues/{issue_id}
POST /api/issues/{issue_id}/promote-to-card
```

返回：

- evidence set。
- issue candidates。
- issue cards。
- 证据绑定关系。
- KPI 绑定关系。
- 跨月状态。

## 10. 数据库支持度与需要迭代的地方

当前数据库设计已经能支持核心方向：

- raw 层可以无损保存 Excel。
- core 层可以保存问卷版本、题目节点、条件边、作答事实。
- semantic 层可以保存分析对象和对象关系。
- ai 层可以保存模型、Prompt、Pipeline、LLM 任务和语义抽取。
- analytics 层可以保存指标、模型结果、证据、问题卡片和 KPI。

但下一阶段需要补强几个点：

### 10.1 模块与问题组需要显式建模

当前 `QuestionNode.module` 是字符串，足够展示 MVP，但不够支持模块治理。

建议新增或虚拟化：

- `module_node`
- `module_hierarchy`
- `question_group`

MVP 可以先通过 `QuestionNode.module` 聚合，后续再迁移为显式表。

### 10.2 Answer Bundle 需要成为稳定查询抽象

当前 `semantic.answer_bundle` 存在，但初始化还没有系统性填充。

MVP 应实现：

- 按 question node 生成 bundle。
- bundle 包含 score / choice / text / node_state。
- bundle 可被 Metric、Path、Text Semantic 等工具复用。

### 10.3 选项解析不能长期依赖字符串切分

当前初始化阶段对 choice 做了基础分隔，适合演示，不适合作为严肃问卷治理。

后续需要：

- 从问卷选项字典或 LLM 结构识别生成 `question_option`。
- 保存原始选项文本和标准化选项值。
- 支持多选题、其他请备注、跨月选项重命名。

### 10.4 跨月问题演进需要关系表

当前能保存单月问卷结构，但跨月题目演进还需要显式关系。

建议新增：

- `question_node_link`

关系类型：

- same_as
- renamed_from
- split_from
- merged_from
- successor_of
- deprecated_by

### 10.5 Harness 评测结果需要结构化

当前有 `human_override` 和 `prompt_revision`，但缺少明确的评测表。

建议新增：

- `ai.evaluation_set`
- `ai.evaluation_item`
- `ai.evaluation_result`

MVP 可以先把评测信息放入 `llm_task` 或 `human_override` 的 JSON 字段。

## 11. MVP 实现边界

下一阶段不应一次性做完整企业系统，而应做一个真正可扩展的系统骨架。

MVP 目标：

- 不再写死续航补能。
- 能展示所有模块和问题节点。
- 能从任意问题节点生成 answer_bundle。
- 能展示评分/选项/文本三类基础事实。
- 能运行或展示 Metric Tool 和 Text Semantic Tool。
- 能打开 Harness 抽屉查看 LLM 运行透明信息。
- 能生成 evidence_set 和 issue_candidate。
- 能把 issue_candidate 展示成问题卡片雏形。

暂不纳入 MVP：

- 完整权限系统。
- 全量因果模型。
- 多团队任务分派。
- 复杂 KPI 看板。
- 真实成本计费系统。

## 12. 验收标准

### 12.1 产品验收

- 页面不再围绕单个“续航补能”硬编码。
- 用户能从月份进入模块，再进入任意问题节点。
- 问卷层级与数据库中的 `question_node/question_edge` 一致。
- 每个问题节点能展示评分、选项、主观文本的可用状态。
- Harness 不作为日常分析一级导航，而作为分析节点抽屉出现；审计账本可提供全量运行记录。
- 证据矩阵展示的是判断过程，而不是装饰性表格。
- 问题卡片能说明问题定义、影响人群、证据、可验证动作和风险。

### 12.2 工程验收

- 前端 API 不再使用 `/demo/endurance` 作为主接口。
- 后端提供通用 `scope -> module -> question -> answer_bundle -> evidence` API。
- 初始化数据能支撑所有 4 月问题节点展示。
- 单元测试覆盖：
  - scope 查询。
  - module/question 列表。
  - answer_bundle 生成。
  - Harness 元数据返回。
  - evidence_set 结构。
- 前端 build 通过。
- 浏览器验证无 console error，主要宽度下无横向溢出。

## 13. 参考

- Bain & Company: Introducing the Net Promoter System
- Bain & Company: The Net Promoter System Inner Loop
- Bain & Company: The Net Promoter System Outer Loop
- Bain & Company: Three Types of Net Promoter Scores
- 既有项目文档：`docs/nps_analysis_methodology_review.md`
- 既有项目设计：`docs/superpowers/specs/2026-05-15-ai-native-nps-analysis-platform-design.md`
