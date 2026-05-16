# NPS 问卷数据库实现方案临时备忘

日期：2026-05-15

## 1. 目标与边界

本备忘记录当前阶段的数据库实现方案，用于后续导入 `NPS—VOC -4月 - PNPS.xlsx` 中的问卷数据，并支持未来由 Python 代码基于数据库数据复现分析过程。

当前明确边界：

- 数据库只存储数据、问卷结构、作答事实和原始记录。
- 分析模型由 Python 实现，包括 NPS、置信区间、相关性、Shapley、VIF、语义分类、主题识别、报告生成等。
- 数据库不存储分析结论、模型结果、PPT 结论或业务洞察。
- 数据库必须支持从结构化数据重新生成既有分析，而不是依赖 Excel 手工处理。

## 2. 当前 Excel 数据情况

源文件包含两个 sheet：

| Sheet | 行数 | 列数 | 说明 |
|---|---:|---:|---|
| `90天NPS源数据` | 8601 | 72 | 滚动源数据，覆盖 2025-09 到 2026-05，多一列 `SourceID` |
| `4月总体` | 324 | 71 | 2026-04 月度子集，不含 `SourceID` |

两个 sheet 的问卷主体字段基本一致。`90天NPS源数据` 去掉 `SourceID` 后，列顺序与 `4月总体` 一致。

因此数据库需要同时支持：

- 全量滚动源数据导入。
- 月度子集导入。
- 同一个问卷样本属于多个数据集的情况。
- 不同 sheet 字段略有差异的情况。

## 3. 总体设计原则

采用两层存储：

1. 原始层：完整保存 Excel 每一行，确保字段不丢失。
2. 标准化层：将题目、选项、跳题逻辑、评分、多选、文本拆成结构化事实表。

核心原则：

- `nps_raw_response.raw_payload` 保证 100% 无损保存原始字段。
- 标准化答案表用于 Python 分析。
- 字段映射表记录 Excel 每一列导入到哪里。
- 问卷逻辑表记录条件分支与递进关系。
- 节点状态表区分“未触发”“触发未答”“已回答”，避免把空值误读为用户没有意见。

## 4. 核心实体关系

```mermaid
erDiagram
    nps_dataset ||--o{ nps_import_batch : has
    nps_import_batch ||--o{ nps_raw_response : contains
    nps_import_batch ||--o{ nps_response : imports
    nps_dataset ||--o{ nps_dataset_response : includes
    nps_response ||--o{ nps_dataset_response : belongs_to

    nps_survey_version ||--o{ nps_question_node : defines
    nps_question_node ||--o{ nps_question_option : has
    nps_question_node ||--o{ nps_question_edge : links

    nps_response ||--o{ nps_response_node_state : has
    nps_response ||--o{ nps_answer_score : has
    nps_response ||--o{ nps_answer_choice : has
    nps_response ||--o{ nps_answer_text : has

    nps_vehicle_model ||--o{ nps_response : owns
    nps_store ||--o{ nps_response : belongs_to
```

## 5. 数据集与导入批次

### nps_dataset

用于区分不同 sheet 或分析范围，避免混淆“90天源数据”和“4月总体”。

```sql
CREATE TABLE nps_dataset (
  dataset_id BIGSERIAL PRIMARY KEY,
  dataset_code TEXT NOT NULL UNIQUE,
  dataset_name TEXT NOT NULL,
  source_file TEXT NOT NULL,
  sheet_name TEXT NOT NULL,
  dataset_type TEXT,
  survey_month TEXT,
  period_start DATE,
  period_end DATE,
  description TEXT
);
```

示例数据：

| dataset_code | sheet_name | dataset_type |
|---|---|---|
| `nps_90d_source` | `90天NPS源数据` | `rolling_source` |
| `nps_2026_04_overall` | `4月总体` | `monthly_subset` |

### nps_import_batch

记录一次导入行为。

```sql
CREATE TABLE nps_import_batch (
  batch_id BIGSERIAL PRIMARY KEY,
  dataset_id BIGINT REFERENCES nps_dataset(dataset_id),
  source_file TEXT NOT NULL,
  sheet_name TEXT NOT NULL,
  survey_month TEXT,
  imported_at TIMESTAMPTZ DEFAULT now(),
  row_count INT
);
```

### nps_dataset_response

支持同一份问卷样本属于多个数据集。

```sql
CREATE TABLE nps_dataset_response (
  dataset_id BIGINT REFERENCES nps_dataset(dataset_id),
  response_id BIGINT REFERENCES nps_response(response_id),
  source_row_no INT,
  PRIMARY KEY(dataset_id, response_id)
);
```

## 6. 原始行存储

### nps_raw_response

每一行 Excel 原始记录完整保存为 JSONB。

```sql
CREATE TABLE nps_raw_response (
  raw_id BIGSERIAL PRIMARY KEY,
  batch_id BIGINT REFERENCES nps_import_batch(batch_id),
  source_row_no INT NOT NULL,
  raw_payload JSONB NOT NULL,
  created_at TIMESTAMPTZ DEFAULT now(),
  UNIQUE(batch_id, source_row_no)
);
```

用途：

- 审计原始数据。
- 重跑导入逻辑。
- 处理临时新增字段。
- 防止标准化字段遗漏导致数据不可恢复。

## 7. 问卷版本与题目结构

### nps_survey_version

```sql
CREATE TABLE nps_survey_version (
  survey_version_id BIGSERIAL PRIMARY KEY,
  survey_code TEXT NOT NULL,
  survey_name TEXT NOT NULL,
  version TEXT NOT NULL,
  effective_month TEXT
);
```

### nps_question_node

把每个题目、逻辑节点、文本追问都抽象成节点。

```sql
CREATE TABLE nps_question_node (
  node_id BIGSERIAL PRIMARY KEY,
  survey_version_id BIGINT REFERENCES nps_survey_version(survey_version_id),
  node_code TEXT NOT NULL UNIQUE,
  node_name TEXT NOT NULL,
  question_text TEXT,
  source_column_name TEXT,
  module_code TEXT,
  node_type TEXT NOT NULL,
  answer_type TEXT,
  parent_node_id BIGINT REFERENCES nps_question_node(node_id),
  display_order INT
);
```

建议 `node_type`：

| node_type | 含义 |
|---|---|
| `score_question` | 评分题 |
| `choice_question` | 单选或多选题 |
| `text_question` | 开放题 |
| `profile_field` | 用户或样本属性 |
| `logic_group` | 逻辑分组 |

建议 `answer_type`：

| answer_type | 含义 |
|---|---|
| `score` | 0-10 评分 |
| `single_choice` | 单选 |
| `multi_choice` | 多选 |
| `text` | 文本 |
| `datetime` | 时间 |
| `numeric` | 数值 |

### nps_question_option

题目选项表。多选解析必须基于这张表，不能简单按逗号切分。

```sql
CREATE TABLE nps_question_option (
  option_id BIGSERIAL PRIMARY KEY,
  node_id BIGINT REFERENCES nps_question_node(node_id),
  option_code TEXT,
  option_text TEXT NOT NULL,
  display_order INT,
  is_other BOOLEAN DEFAULT false
);
```

### nps_question_edge

记录条件分支与递进关系。

```sql
CREATE TABLE nps_question_edge (
  edge_id BIGSERIAL PRIMARY KEY,
  survey_version_id BIGINT REFERENCES nps_survey_version(survey_version_id),
  from_node_id BIGINT REFERENCES nps_question_node(node_id),
  to_node_id BIGINT REFERENCES nps_question_node(node_id),
  edge_type TEXT NOT NULL,
  condition_json JSONB,
  condition_desc TEXT,
  display_order INT
);
```

示例逻辑：

| from | condition | to |
|---|---|---|
| 总体推荐评分 | `score >= 9` | 总体推荐原因 |
| 总体推荐评分 | `score <= 8` | 总体改进方向 |
| 是否进店维保 | `answer = 是` | 维保服务评分 |
| 产品体验评分 | `score <= 8` | 产品体验改进方向 |
| 产品体验改进方向 | `contains(续航补能)` | 续航补能链路 |
| 续航补能评分 | `score <= 8` | 续航补能不满意开放题 |

## 8. 字段映射

### nps_source_column_mapping

记录 Excel 每一列对应哪个节点或样本字段。

```sql
CREATE TABLE nps_source_column_mapping (
  mapping_id BIGSERIAL PRIMARY KEY,
  survey_version_id BIGINT REFERENCES nps_survey_version(survey_version_id),
  source_column_name TEXT NOT NULL,
  node_id BIGINT REFERENCES nps_question_node(node_id),
  target_table TEXT,
  target_field TEXT,
  import_rule TEXT,
  is_preserved_in_raw BOOLEAN DEFAULT true,
  UNIQUE(survey_version_id, source_column_name)
);
```

用途：

- 确认 71/72 列是否全部有归宿。
- 支持不同 sheet 字段不完全一致。
- 处理 `SourceID` 这类只在部分 sheet 出现的字段。
- 避免分析脚本拿错字段。

## 9. 样本主表与维度表

### nps_response

```sql
CREATE TABLE nps_response (
  response_id BIGSERIAL PRIMARY KEY,
  batch_id BIGINT REFERENCES nps_import_batch(batch_id),
  survey_version_id BIGINT REFERENCES nps_survey_version(survey_version_id),
  raw_id BIGINT REFERENCES nps_raw_response(raw_id),
  survey_dispatch_id TEXT,
  customer_no TEXT,
  source_id TEXT,
  submitted_at TIMESTAMPTZ,
  trigger_at TIMESTAMPTZ,
  survey_month TEXT,
  vehicle_model_id BIGINT,
  store_id BIGINT,
  gender TEXT,
  age NUMERIC,
  platform_type TEXT,
  ip_address TEXT,
  duration_seconds INT
);
```

说明：

- `survey_dispatch_id` 对应 `问卷下发ID`。
- `customer_no` 对应 `客户靓号`。
- `source_id` 对应第一个 sheet 中的 `SourceID`。

### nps_vehicle_model

```sql
CREATE TABLE nps_vehicle_model (
  vehicle_model_id BIGSERIAL PRIMARY KEY,
  model_name TEXT NOT NULL UNIQUE
);
```

### nps_store

```sql
CREATE TABLE nps_store (
  store_id BIGSERIAL PRIMARY KEY,
  region_name TEXT,
  city_name TEXT,
  store_name TEXT NOT NULL,
  UNIQUE(region_name, city_name, store_name)
);
```

## 10. 作答路径状态

### nps_response_node_state

记录每个样本在每个问题节点上的状态。

```sql
CREATE TABLE nps_response_node_state (
  response_id BIGINT REFERENCES nps_response(response_id),
  node_id BIGINT REFERENCES nps_question_node(node_id),
  state TEXT NOT NULL,
  triggered_by_edge_id BIGINT REFERENCES nps_question_edge(edge_id),
  skip_reason TEXT,
  PRIMARY KEY(response_id, node_id)
);
```

建议 `state`：

| state | 含义 |
|---|---|
| `answered` | 已回答 |
| `triggered_unanswered` | 已触发但未回答 |
| `not_triggered` | 条件未满足，所以未出现 |
| `not_applicable` | 不适用 |
| `unknown` | 无法判断 |

这张表是复现跳题逻辑和判断空值含义的关键。

## 11. 答案事实表

### nps_answer_score

```sql
CREATE TABLE nps_answer_score (
  response_id BIGINT REFERENCES nps_response(response_id),
  node_id BIGINT REFERENCES nps_question_node(node_id),
  score_value NUMERIC NOT NULL,
  PRIMARY KEY(response_id, node_id)
);
```

### nps_answer_choice

多选题一项一行。

```sql
CREATE TABLE nps_answer_choice (
  choice_answer_id BIGSERIAL PRIMARY KEY,
  response_id BIGINT REFERENCES nps_response(response_id),
  node_id BIGINT REFERENCES nps_question_node(node_id),
  option_id BIGINT REFERENCES nps_question_option(option_id),
  option_text_raw TEXT,
  other_text TEXT
);
```

### nps_answer_text

```sql
CREATE TABLE nps_answer_text (
  response_id BIGINT REFERENCES nps_response(response_id),
  node_id BIGINT REFERENCES nps_question_node(node_id),
  answer_text TEXT NOT NULL,
  PRIMARY KEY(response_id, node_id)
);
```

## 12. 续航补能链路示例

以“续航补能”为例，数据库应能通过同一个 `response_id` 串起：

```text
总体推荐评分
  -> 产品体验评分
    -> 产品体验改进方向是否选择续航补能
      -> 续航补能满意度评分
        -> 续航补能判断依据
          -> 续航补能不满意开放反馈
```

Python 可通过 SQL 获取建模宽表：

```sql
SELECT
  r.response_id,
  r.survey_dispatch_id,
  vm.model_name,
  overall.score_value AS overall_score,
  product.score_value AS product_score,
  range_score.score_value AS range_charging_score,
  EXISTS (
    SELECT 1
    FROM nps_answer_choice ac
    JOIN nps_question_node q ON q.node_id = ac.node_id
    JOIN nps_question_option o ON o.option_id = ac.option_id
    WHERE ac.response_id = r.response_id
      AND q.node_code = 'q_product_improvement'
      AND o.option_text = '续航补能（含能耗、续航、充电、放电）'
  ) AS selected_range_as_product_improvement
FROM nps_response r
LEFT JOIN nps_vehicle_model vm
  ON vm.vehicle_model_id = r.vehicle_model_id
LEFT JOIN nps_answer_score overall
  ON overall.response_id = r.response_id
LEFT JOIN nps_question_node q_overall
  ON q_overall.node_id = overall.node_id
 AND q_overall.node_code = 'q_overall_recommend'
LEFT JOIN nps_answer_score product
  ON product.response_id = r.response_id
LEFT JOIN nps_question_node q_product
  ON q_product.node_id = product.node_id
 AND q_product.node_code = 'q_product_experience'
LEFT JOIN nps_answer_score range_score
  ON range_score.response_id = r.response_id
LEFT JOIN nps_question_node q_range
  ON q_range.node_id = range_score.node_id
 AND q_range.node_code = 'q_range_charging_score';
```

## 13. 导入实现要点

导入程序建议由 Python 实现，数据库只作为数据存储。

导入顺序：

1. 创建或获取 `nps_dataset`。
2. 创建 `nps_import_batch`。
3. 逐行写入 `nps_raw_response`。
4. 写入或复用 `nps_response`。
5. 写入 `nps_dataset_response`。
6. 根据 `nps_source_column_mapping` 抽取标准化字段。
7. 评分题写入 `nps_answer_score`。
8. 单选/多选题基于 `nps_question_option` 解析后写入 `nps_answer_choice`。
9. 开放题写入 `nps_answer_text`。
10. 根据 `nps_question_edge` 计算并写入 `nps_response_node_state`。

## 14. 是否需要继续迭代

当前方案可以完整存储两个 sheet 的所有问卷信息，并支持 Python 基于数据库复现分析。

仍需后续细化的点：

1. 完整梳理 71/72 列字段映射。
2. 建立所有多选题的选项字典，避免逗号误切。
3. 明确每个节点的 `node_code` 命名规范。
4. 明确 `nps_question_edge.condition_json` 的格式。
5. 决定同一 `survey_dispatch_id` 在不同 dataset 中是否复用同一个 `response_id`。
6. 为导入脚本增加完整性校验：
   - 原始行数是否一致。
   - 每列是否有映射。
   - 每个非空单元格是否有标准化归宿。
   - 多选原始文本是否全部匹配到选项。
   - 节点状态是否与跳题逻辑一致。

## 15. 暂定结论

数据库最终定位为：

```text
数据库 = 问卷事实库
Python = 分析与建模层
报告/PPT = Python 输出产物
```

这套设计支持：

- 完整导入 `4月总体`。
- 完整导入 `90天NPS源数据`。
- 保留 `SourceID` 等差异字段。
- 区分 rolling source 与 monthly subset。
- 复现 NPS、置信区间、相关性、驱动模型、语义分类和问卷质量审视所需的数据输入。
- 避免未来分析继续依赖 Excel 宽表和手工字段理解。
