# NPS 数据库字段 Review 台账

日期：2026-05-17

## 1. 文档目的

本文件用于持续记录 NPS 系统数据库字段、导入映射、问卷结构推断、作答事实表和前端数据对象之间的字段语义问题。

后续所有与字段口径相关的 review 结论都应沉淀到这里，尤其是：

- 原始 Excel 字段应该进入哪张表、哪个字段。
- 字段是样本元数据、答卷主键、问卷题目、选项答案、主观文本，还是模型/治理派生产物。
- 字段是否被错误纳入 `core.question_node`。
- 字段是否会影响 Dashboard、问卷结构树、原始数据浏览、LLM 输入和 Harness 可追溯性。
- 字段是否需要唯一约束、索引、审计记录或迁移脚本。

## 2. 当前总体判断

当前导入链路存在一个重要分层问题：部分样本级元数据列被当作问卷题目进入了 `core.question_node` 和 `core.response_node_state`。

这会造成三个后果：

1. 问卷结构树中出现不该出现的元数据字段。
2. 结构缺口服务把元数据字段识别成 `orphan_question`。
3. 真正应作为回收问卷唯一主键的字段没有进入 `core.response.source_id` 或稳定业务键字段。

本轮已确认的代表字段是 `问卷下发ID`。

## 3. 问题台账

| 编号 | 状态 | 严重度 | 字段/对象 | 当前行为 | 期望行为 | 影响范围 |
|---|---|---|---|---|---|---|
| DB-FIELD-001 | Open | P1 | `问卷下发ID` | 未作为 `core.response.source_id`；当前 `source_id` 使用 `SourceID` | `问卷下发ID` 应作为每一个回收问卷的唯一业务主键 | 样本追溯、原始数据浏览、去重、跨表关联、Harness |
| DB-FIELD-002 | Open | P1 | `问卷下发ID` | 被建成 `core.question_node`，`question_type=attribute`，`analysis_level=question` | 应作为 response/respondent metadata，不进入问卷题目结构树 | 问卷结构树、结构缺口、分析对象列表 |
| DB-FIELD-003 | Open | P2 | `问卷下发ID` | 不在 `core.response.attributes_json` 中 | 应在 `attributes_json` 中保留原始字段，便于审计和下载 | 原始数据复核、SQL Copilot、数据对象 |
| DB-FIELD-004 | Open | P2 | `SOURCE_ATTRIBUTE_COLUMNS` | 只包含 `SourceID`、`车辆型号`、`提交月份` | 至少补充 `问卷下发ID`，并重新定义“样本元数据字段白名单/黑名单” | 导入、属性保留、字段治理 |
| DB-FIELD-005 | Open | P2 | `core.response.source_id` | 数据库没有唯一约束或明确业务主键约束 | 根据业务定义添加唯一约束，或明确使用 `问卷下发ID` 建唯一业务键 | 数据一致性、重复导入、追溯 |
| DB-FIELD-006 | Open | P2 | 测试 fixture | 测试数据没有覆盖 `问卷下发ID` | 增加含 `问卷下发ID` 的 fixture 和回归测试 | 回归保护 |

## 4. 已核验证据

### 4.1 `问卷下发ID` 的唯一性

当前数据库中，按原始行 `raw.excel_row.row_json ->> '问卷下发ID'` 统计：

| 月份 | 样本数 | 不同问卷下发ID数 | 缺失问卷下发ID数 |
|---|---:|---:|---:|
| 2025-09 | 1020 | 1020 | 0 |
| 2025-10 | 1440 | 1440 | 0 |
| 2025-11 | 1242 | 1242 | 0 |
| 2025-12 | 974 | 974 | 0 |
| 2026-01 | 1365 | 1365 | 0 |
| 2026-02 | 1019 | 1019 | 0 |
| 2026-03 | 1174 | 1174 | 0 |
| 2026-04 | 324 | 324 | 0 |
| 2026-05 | 43 | 43 | 0 |

全量 8601 条样本中，`问卷下发ID` 未发现重复。

### 4.2 当前 `core.response.source_id` 与 `问卷下发ID` 不一致

当前库中：

- `core.response.source_id` 使用的是 `SourceID` 的长编码。
- `core.response.source_id = raw.excel_row.row_json ->> '问卷下发ID'` 的行数为 0。
- 每月 `distinct source_id` 与 `distinct 问卷下发ID` 数量都等于样本数，但两者不是同一个字段。

### 4.3 当前错误结构缺口样例

gap key：

```text
2026-04:orphan_question:79dd79cc-70ea-488b-a7cf-8f479e8e57cb
```

对应节点：

| 字段 | 当前值 |
|---|---|
| `display_name` | `问卷下发ID` |
| `source_column` | `问卷下发ID` |
| `question_type` | `attribute` |
| `analysis_level` | `question` |
| `business_domain` | `其他` |
| `parent_question_id` | `NULL` |
| `answered_count` | 324 |

该 gap 当前被判断为：

```text
gap_type: orphan_question
summary: 问卷下发ID 有作答记录，但没有明确父节点。
```

Review 结论：这不是一个真实问卷结构缺口，而是元数据字段被错误纳入问卷结构导致的误报。

## 5. 相关代码位置

| 代码位置 | 当前职责 | Review 结论 |
|---|---|---|
| `src/nps_platform/constants.py` | 定义月份字段和属性字段白名单 | `SOURCE_ATTRIBUTE_COLUMNS` 缺少 `问卷下发ID` |
| `src/nps_platform/initialization.py::_source_id` | 从原始行选择 `response.source_id` | 候选字段未包含 `问卷下发ID` |
| `src/nps_platform/initialization.py::_attribute_values` | 保留 response/respondent attributes | 因 `问卷下发ID` 已进入 structure nodes 且不在白名单，导致未保留 |
| `src/nps_platform/inference/survey_builder.py::build_survey_structure` | 从 Excel 列构建问卷结构节点 | 当前对所有列建节点，缺少元数据字段过滤 |
| `src/nps_platform/inference/question_rules.py::infer_question_profile` | 推断题型 | `问卷下发ID` 被推断为 `attribute`，但后续仍进入题目结构 |
| `src/nps_platform/inference/analysis_hierarchy.py::infer_analysis_metadata` | 推断分析层级 | attribute 类型兜底成 `analysis_level=question` |
| `src/nps_platform/services/structure_gaps.py` | 生成结构缺口 | 对误入结构树的元数据字段生成 `orphan_question` |
| `src/nps_platform/services/raw_answers.py` | 原始答案长表 | `source_id` 展示的不是业务定义的回收问卷唯一主键 |

## 6. 建议修复方向

### 6.1 字段分层

导入前应先把 Excel 列分为至少四类：

| 字段类别 | 说明 | 目标位置 |
|---|---|---|
| 回收问卷主键 | 每一份回收问卷的唯一业务 ID，例如 `问卷下发ID` | `core.response.source_id` 或专门业务键字段 |
| 样本元数据 | 车辆型号、月份、渠道、门店、用户属性等 | `core.response.attributes_json` / `core.respondent.attributes_json` |
| 真实问卷题目 | 评分题、多选题、单选题、开放题 | `core.question_node` + answer tables |
| 系统派生字段 | 结构缺口、分析对象、模型结果 | service / analytics / ai schema |

### 6.2 `问卷下发ID` 的目标语义

建议明确为：

```text
问卷下发ID = 每一个回收问卷的唯一业务主键
```

落库建议：

- `core.response.source_id = 问卷下发ID`
- `core.response.attributes_json['问卷下发ID'] = 原始值`
- 不创建对应 `core.question_node`
- 不创建对应 `core.response_node_state`
- 不出现在问卷结构树、分析对象列表、结构缺口表

### 6.3 约束与索引

待决策：

1. 是否给 `core.response.source_id` 添加全局唯一约束。
2. 如果同一回收问卷可能在多个导入批次或多个数据集重复出现，是否需要引入 dataset membership 表，而不是重复创建 response。
3. 是否保留 `SourceID`，如果保留，它应作为外部平台样本标识、导入源标识，还是普通 attribute。
4. 是否新增显式字段，例如：

```text
core.response.dispatch_id
core.response.external_source_id
core.response.source_id
```

避免 `source_id` 语义过载。

## 7. 待补充字段清单

后续 review 时按此格式补充。

| 原始字段名 | 当前落点 | 期望落点 | 字段类别 | 是否唯一 | 是否进入问卷结构 | 状态 | 备注 |
|---|---|---|---|---|---|---|---|
| `问卷下发ID` | `core.question_node`、raw JSON | `core.response.source_id`、`attributes_json` | 回收问卷主键 | 是 | 否 | Open | 当前误报 orphan_question |
| `SourceID` | `core.response.source_id`、`attributes_json` | 待定 | 外部来源 ID / 样本元数据 | 当前看似唯一 | 否 | Open | 需确认业务含义 |
| `车辆型号` | `attributes_json` | `attributes_json`，后续可规范化维表 | 样本元数据 | 否 | 否 | To Review | 当前在白名单中 |
| `提交月份` | `attributes_json` | `attributes_json` + period 过滤主字段 | 样本元数据 | 否 | 否 | To Review | 当前作为月份主轴 |

## 8. 待补充检查 SQL

后续可在这里追加字段 review 用 SQL。

```sql
-- 按月份统计问卷下发ID唯一性
select
  r.attributes_json ->> '提交月份' as period_key,
  count(*) as response_count,
  count(distinct nullif(trim(er.row_json ->> '问卷下发ID'), '')) as distinct_dispatch_id_count,
  count(*) filter (where nullif(trim(er.row_json ->> '问卷下发ID'), '') is null) as missing_dispatch_id_count
from core.response r
join raw.excel_row er on er.id = r.raw_row_id
group by r.attributes_json ->> '提交月份'
order by r.attributes_json ->> '提交月份';

-- 检查 response.source_id 是否等于问卷下发ID
select
  r.attributes_json ->> '提交月份' as period_key,
  count(*) as response_count,
  count(*) filter (where r.source_id = er.row_json ->> '问卷下发ID') as source_equals_dispatch_rows
from core.response r
join raw.excel_row er on er.id = r.raw_row_id
group by r.attributes_json ->> '提交月份'
order by r.attributes_json ->> '提交月份';

-- 检查问卷下发ID是否误入 question_node
select
  id,
  source_column,
  display_name,
  question_type,
  analysis_level,
  parent_question_id,
  business_domain
from core.question_node
where source_column = '问卷下发ID';
```

## 9. 后续维护规则

新增字段问题时，至少补充：

1. 问题编号。
2. 字段名或对象名。
3. 当前落点。
4. 期望落点。
5. 影响范围。
6. 数据证据或复现 SQL。
7. 当前状态。
8. 修复决策和代码位置。

状态建议：

- `Open`：问题已确认，未修复。
- `In Progress`：正在修复或验证。
- `Blocked`：等待业务定义或迁移决策。
- `Fixed`：代码已修复。
- `Verified`：重导入或测试已验证。
- `Won't Fix`：明确决定不修。
