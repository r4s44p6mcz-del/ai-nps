# 语义分析运行 V1 规格

日期：2026-05-17  
状态：待实现  
适用分支：`redesign/nps-system-ui-v2`  
上游规格：

- `docs/superpowers/specs/2026-05-15-ai-native-nps-analysis-platform-design.md`
- `docs/superpowers/specs/2026-05-16-ai-native-nps-product-logic-design.md`
- `docs/superpowers/specs/2026-05-17-analysis-object-detail-v1-design.md`

## 1. 目标

语义分析运行 V1 的目标，是把当前“展示已有 LLM 结果”的对象详情，推进为“可从分析对象发起一次真实、可追踪、可复现的 LLM 主观题分析运行”。

本阶段仍然遵循项目的分析主线：

```text
月份
-> 板块
-> 分析对象 / 问题
-> 评分、选项、主观答文本
-> 传统模型诊断
-> LLM 主观反馈结构化
-> 证据与问题候选
-> Harness 透明追踪
```

LLM Harness 仍是横切机制，不新增为一级页面。用户在分析对象详情中运行或重跑语义分析，结果回到同一个分析上下文中展示。

## 2. 用户场景

分析人员进入某个月份，例如 `2025-09`，进入 `产品体验评分` 板块，点击 `续航补能评分`。

系统已经能展示：

- 续航补能评分的 NPS 化指标、0-8 分占比和样本数。
- 与产品体验评分的驱动诊断。
- 沿问卷跳转关系找到 `续航补能不满意原因`。
- 已有 LLM 语义结果和 Harness 追踪。

V1 新增动作：

用户点击 `运行语义分析` 后，系统按当前对象关联到的主观题构造一次 LLM 调用，调用 DeepSeek 或配置中的 LLM Provider，持久化输入、输出、解析结果与 Pipeline 账本。运行完成后，当前详情区刷新，Harness 按钮可以打开最新运行追踪。

## 3. 非目标

本轮不做：

- 全月所有主观题批量运行。
- 后台任务队列、异步进度条或取消任务。
- Prompt 在线编辑器。
- 多模型对比。
- 人工审核与覆盖流程。
- 跨月主题漂移分析。
- 问题卡片自动生成的完整闭环。

这些能力依赖本阶段的运行账本和透明追踪，但不应混入当前切片。

## 4. 调用单元

默认调用单元保持为：

```text
月份 × 问卷版本 × 主观题
```

在代码中对应：

- `period_key`
- `survey_version_id`
- `question_node_id`
- `question_name`
- `analysis_object_id`
- `analysis_object_name`
- `upstream_context`
- `texts`

`texts` 只取当前月份、当前问卷版本、当前主观题的有效文本。V1 不做分群拆分。

## 5. 后端 API 契约

新增接口：

```text
POST /api/months/{period_key}/analysis-objects/{object_id}/semantic-runs
```

请求体：

```json
{
  "dry_run": false,
  "max_samples": 80,
  "provider": null,
  "model_name": null
}
```

字段规则：

- `dry_run`
  - `true`：只构造调用单元和 Harness 预览，不请求模型，不写 `LlmRawOutput` 或 `SemanticExtraction`。
  - `false`：执行真实模型调用并持久化结果。
- `max_samples`
  - 默认 80。
  - 最小 1，最大 500。
  - 用于控制单次调用输入文本量，符合渐进暴露原则。
- `provider`
  - 为空时使用 `Settings.default_llm_provider`。
  - V1 支持 `deepseek` 与 `fake`。
- `model_name`
  - 为空时使用 settings 中的模型名。

响应体：

```json
{
  "task_id": "uuid",
  "run_id": "uuid",
  "raw_output_id": "uuid-or-null",
  "period_key": "2025-09",
  "analysis_object_id": "uuid",
  "semantic_question_id": "uuid",
  "semantic_question_name": "续航补能不满意原因",
  "status": "completed",
  "dry_run": false,
  "text_count": 263,
  "input_sample_count": 80,
  "parsed_item_count": 80,
  "provider": "deepseek",
  "model_name": "deepseek-v4",
  "harness_trace_url": "/api/harness/llm-tasks/{task_id}",
  "warnings": []
}
```

错误规则：

- 找不到月份或对象：`404`。
- 当前对象无法沿问卷结构找到主观题：`422`。
- 当前主观题没有有效文本：`422`。
- Provider 不支持：`422`。
- DeepSeek 缺少 API key 或 base URL：`422`，错误信息必须明确指出缺少配置。
- 模型返回非 JSON 或结构不符合 schema：接口返回 `200`，任务状态为 `failed_parse`，同时保存原始输出，便于 Harness 审计。
- 模型调用异常：接口返回 `200`，任务状态为 `failed_model_call`，保存 raw input 和错误 payload。

## 6. Provider 设计

V1 以一个小型 provider 抽象实现，不引入复杂框架。

Provider 接口：

```python
class LlmProvider(Protocol):
    provider: str
    model_name: str

    def run_json(self, *, prompt: str, payload: dict[str, Any]) -> dict[str, Any]:
        ...
```

实现：

- `FakeJsonLlmProvider`
  - 用于测试和无 key 环境。
  - 复用现有规则型语义分类逻辑。
- `DeepSeekJsonLlmProvider`
  - 使用 OpenAI compatible chat completions。
  - URL 来自 `Settings.deepseek_base_url`。
  - API key 来自 `Settings.deepseek_api_key`。
  - 模型来自 `Settings.deepseek_model` 或请求覆盖值。
  - 使用 `temperature=0`。

DeepSeek 调用格式：

```json
{
  "model": "deepseek-v4",
  "messages": [
    {"role": "system", "content": "SUBJECTIVE_SEMANTIC_PROMPT_V1"},
    {"role": "user", "content": "JSON payload"}
  ],
  "temperature": 0,
  "response_format": {"type": "json_object"}
}
```

如果 DeepSeek 网关不支持 `response_format`，服务捕获错误后以不带 `response_format` 的请求重试一次，并在 raw input 中记录重试策略。

## 7. 持久化规则

一次非 dry-run 运行必须写入：

- `ai.model_registry`
  - 复用相同 provider/model 的记录；不存在则创建。
- `ai.prompt_template`
  - 复用 `prompt_key='subjective_semantic'` 且 `version='v1'` 的记录；不存在则创建。
- `ai.pipeline_definition`
  - 复用 `pipeline_key='analysis_object_semantic_v1'`；不存在则创建。
- `ai.pipeline_node_definition`
  - 至少包含 `subjective_llm_semantic`。
- `ai.pipeline_run`
  - 一次用户触发对应一条 run。
- `ai.pipeline_node_run`
  - 节点 key 为 `subjective_llm_semantic`。
- `ai.llm_task`
  - `task_key` 格式为：

```text
{period_key}:{survey_version_id}:{semantic_question_id}:subjective_semantic:v1:{timestamp}
```

- `ai.llm_raw_output`
  - 保存 raw input、raw output、latency。
- `ai.semantic_extraction`
  - 保存解析后的每个 item。

dry-run 只创建 `pipeline_run`、`pipeline_node_run`、`llm_task`，状态为 `dry_run`，不创建 raw output 和 semantic extraction。

## 8. 语义输出结构

V1 沿用现有主观题输出字段：

- `text`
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

解析器必须做宽容规范化：

- 顶层不是 dict：解析失败。
- 顶层没有 `items`：解析失败。
- `items` 不是 list：解析失败。
- item 缺字段时补空字符串或默认值，并标记 `needs_review=true`。
- confidence 无法解析时置为 0，并标记 `needs_review=true`。

## 9. 前端交互

在 `AnalysisObjectDetailPanel` 的 LLM 语义区增加按钮：

- 无可分析主观题：按钮不可用，显示原因。
- 有主观题且有文本：按钮可用。
- 点击后调用新增 POST 接口。
- 运行时显示 `正在运行语义分析...`。
- 完成后刷新当前对象详情。
- 如果响应返回 `task_id`，自动启用 Harness 入口查看最新任务。

按钮文案：

- 有已有结果：`重跑语义分析`
- 无已有结果：`运行语义分析`

V1 不做确认弹窗。因为运行单元限定在单月单题，且 max_samples 有上限。

## 10. Harness 透明字段

运行完成后，`/api/harness/llm-tasks/{task_id}` 必须能展示：

- provider
- model_name
- prompt_template
- input_scope
- max_concurrency
- batch_size
- raw_input
- raw_output
- parsed_output
- raw_output_selection_policy
- can_rerun

对于失败任务，Harness 也必须能打开，并展示错误 payload。

## 11. 验收标准

后端：

- `fake` provider 下，`续航补能评分` 能创建一条 completed task。
- dry-run 不创建 raw output。
- DeepSeek provider 缺 key 时返回 `422`，不写错误的 completed task。
- 模型输出解析失败时保存 raw output，任务状态为 `failed_parse`。
- Harness 能打开最新任务。

前端：

- 在续航补能详情中能点击 `重跑语义分析`。
- 运行完成后详情区刷新，语义题目、当前文本量、解析输出量、任务 id 更新。
- Harness 抽屉能打开新任务。
- `npm run build` 通过。

测试：

- 后端新增 API 测试覆盖 fake provider、dry-run、配置错误。
- Provider 单元测试覆盖 fake provider 和 DeepSeek 缺 key错误。
- 前端至少通过 TypeScript build。

## 12. 风险与约束

- 同步调用 DeepSeek 可能较慢。V1 限制 `max_samples`，不做批量长任务。
- 当前 DB schema 没有专门的任务错误字段，错误 payload 放入 `LlmRawOutput.raw_output_json`，任务状态标记为 `failed_model_call` 或 `failed_parse`。
- 真实 DeepSeek 响应字段可能与 OpenAI compatible 格式略有差异，Provider 需要只依赖常见的 `choices[0].message.content`。
- V1 只从当前对象沿问卷路径找第一个有文本的下游主观题，不处理多个主观题合并调用。
