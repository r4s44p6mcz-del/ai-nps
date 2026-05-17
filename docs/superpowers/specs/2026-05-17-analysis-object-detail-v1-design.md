# 分析对象详情 V1 规格

日期：2026-05-17  
状态：执行中  
适用分支：`redesign/nps-system-ui-v2`  
上游规格：`2026-05-17-nps-vertical-layout-a-design.md`

## 1. 目标

分析对象详情 V1 的目标，是把当前 Phase 2 的“前端骨架”推进到“分析能力可用”：

```text
月份
-> 板块
-> 子对象 / 问题
-> 评分、选项、主观文本
-> 驱动模型 / LLM 调用单元 / 证据
-> Harness 透明层
```

本阶段不是新增一个独立工具页，而是在现有板块分析工作台中，当用户点击某个下级对象或问题时，沿页面纵向展开详情。

## 2. 用户场景

用户在月度驾驶舱进入 `产品体验评分` 板块后，看到直属下级对象，如 `续航补能评分`、`辅助驾驶`、`空间舒适体验`。

点击某个对象后，页面下方展示：

- 当前对象的样本边界。
- 评分/NPS 化指标。
- 选项分布。
- 主观文本量级与样例。
- 可用分析工具。
- Driver 结果概览。
- LLM 主观题调用单元与已有语义结果。
- 证据集合与候选问题。
- Harness 透明入口。

这样用户能从“列表里有哪些对象”进入“这个对象为什么值得关注、证据是什么”。

## 3. 后端契约

新增接口：

```text
GET /api/months/{period_key}/analysis-objects/{object_id}/detail
```

返回结构：

- `period_key`
- `object`
  - 当前 `AnalysisObjectSummary`
- `answer_bundle`
  - 复用当前 `AnswerBundleResponse` 语义
  - 包括评分、选项、文本、节点状态、上下游问题、可用工具
- `driver_result`
  - 当前对象与同板块/直属同级对象对总体体验或父级评分的初版驱动关系
  - 输出 `run_driver_suite` 的核心结果：相关、Ridge 系数、稳定性、样本数
  - 如果数据不足，返回 `available=false` 和原因
- `semantic_summary`
  - 一个对象若有主观文本，则构造 `one_month_one_open_question` 调用单元预览
  - 如数据库已有 LLM task/raw output/semantic extraction，则返回 task id、item count、主题列表
  - 如果没有文本，返回 `available=false`
- `evidence_set`
  - 当前 V1 先融合已有 evidence/issue skeleton，并补充基于当前对象的 metric/driver/semantic 证据摘要
- `harness`
  - 当前对象可打开的 Harness 线索
  - 若存在 LLM task，返回 `llm_task_id`
  - 若暂无任务，返回透明字段、上下文范围和不可重跑原因

## 4. Driver V1 规则

Driver V1 不追求完整因果解释，只做可解释的初版驱动诊断。

规则：

- 目标优先级：
  1. 当前对象的父级评分题。
  2. `总体体验评分`。
- 特征优先级：
  1. 当前对象的直属同级子对象评分。
  2. 如果当前对象本身是评分题，则使用当前对象作为单特征解释目标。
- 样本范围：
  - 仅当前月份。
  - 仅同时有目标分和特征分的样本。
- 数据不足时：
  - 少于 3 个有效样本，或者目标/特征无波动，不生成模型结论。
  - 前端展示“待补数据”，不把空模型伪装为结论。

## 5. LLM / Semantic V1 规则

本轮不强制实时调用 DeepSeek。原因是当前切片要先完成“分析结果承载位置和透明结构”，避免模型执行与前端接入耦合。

V1 做三件事：

- 对有主观文本的问题，构造 `build_subjective_unit` 预览。
- 读取已有 `LlmTask`、`LlmRawOutput`、`SemanticExtraction`，如果能匹配到当前月份和问题，则展示已有语义结果。
- 提供 Harness 入口，展示 task id、prompt、模型、输入输出和 parsed output。

下一阶段再做真实重跑：

```text
POST /api/months/{period_key}/analysis-objects/{object_id}/semantic-runs
```

## 6. 前端设计

在 `BoardWorkbenchPage` 中增加详情区，位置在直属下级对象表之后、同级参考图之前。

结构：

```text
直属下级对象表
当前对象详情
  - 评分/选项/文本答案束
  - Driver 诊断
  - LLM 语义摘要
  - 证据与候选问题
  - Harness 按钮
同级板块参考图
```

交互规则：

- 点击 board 对象：仍然选择板块。
- 点击 sub_domain / question / text_question：选中为详情对象，不改变当前板块。
- 没有详情对象时，详情区显示提示：选择一个下级对象查看评分、文本和证据。
- Harness 按钮只在详情对象存在时启用。
- 若后端返回 `llm_task_id`，点击 Harness 获取 `/api/harness/llm-tasks/{task_id}` 明细。
- 若没有 `llm_task_id`，Harness 抽屉展示当前对象上下文和“暂无模型任务”的透明占位。

## 7. 验收标准

后端：

- 新接口能返回 `2025-09` 的 `续航补能评分` 详情。
- 返回对象包含 `answer_bundle`、`driver_result`、`semantic_summary`、`evidence_set`、`harness`。
- 数据不足时返回明确 `available=false`，不抛 500。

前端：

- 在产品体验板块点击 `续航补能评分` 后，出现当前对象详情区。
- 详情区显示评分摘要、文本量级、Driver 状态、LLM 调用单元、证据摘要。
- 页面仍保持单列纵向主线。
- Harness 抽屉能从详情区打开。
- `npm run build` 通过。
- 浏览器无乱码、无页面级横向溢出、无运行时错误。

## 8. 非目标

本轮不做：

- 真实 DeepSeek 重跑。
- Prompt 在线编辑。
- 多模型对比。
- Shapley/因果模型生产化。
- issue card 人工确认流。
- 跨月主题漂移。
