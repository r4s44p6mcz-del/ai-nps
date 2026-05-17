# NPS Business Data Model Refactor Design

日期：2026-05-17  
分支：`codex/nps-business-data-model-refactor`  
状态：已确认设计  
依据文档：`docs/nps_business_data_model_review.md`、`docs/nps_database_field_review.md`

## 1. 背景

当前系统已经形成旧的 `core.question_node / core.response / answer_*` 问卷结构和工作台链路，但最新业务 review 明确指出：系统不能继续围绕旧的“题目节点推断”抽象演进。新的事实层必须表达用户确认的业务对象模型：

```text
Response -> ResponseAttributes -> Group -> GroupField -> Answer
```

这次第一阶段不是修补旧表，也不是为了兼容旧初始化链路而折中。目标是在全新的 `nps_business` schema 中建立独立、可审计、可查询的业务事实层。旧链路可以继续存在，但它不决定新模型边界、命名、表结构、导入语义或服务接口。

## 2. 已确认决策

1. 第一阶段聚焦数据入库与核心业务模型校正。
2. 新模型落到独立 schema：`nps_business`。
3. 数据源只接 `90天NPS源数据`，它是规范源表。
4. 第一阶段完整覆盖已确认 Group：综合、销售服务、交付服务、售后服务、维保服务、售后支持服务、品牌形象、产品质量、实际质量问题、质量担忧、产品体验、8 个产品属性 Group，以及所有产品属性 basis Group。
5. 验收重点为数据库事实正确性 + 可浏览验证入口。
6. CLI 与 API 都做，但保持很薄，二者复用同一组 service。
7. 新主入口为 `business-init`，不围绕旧 `initialize` 兼容。
8. `business-init` 支持 reset 和 upsert。
9. upsert 以 `survey_dispatch_id` 全局唯一。
10. 配置变化或重导时，保留 response，覆盖重算该 response 的 group state、field state、answer 和 choice item。
11. 第一阶段不保留 import run 账本。
12. Group、Field、Option、RouteRule 等业务配置导入后落库为元数据表。
13. Group / Field 定义采用单个 YAML 配置文件驱动：`configs/nps_business/avatr_90day_v1.yaml`。
14. 配置文件必须有严格校验器。
15. 答案事实采用统一 `answer` 表 + 多选拆分 `answer_choice_item` 子表。
16. 选项字典做到字段级 option dictionary，并预留跨 Group taxonomy 映射。
17. 每个 response 对每个 Group 显式生成 reach state。

## 3. 设计目标

### 3.1 业务目标

- 月份仍是分析第一主轴，所有查询从 `response_attribute.submitted_month` 回到明确业务月份。
- Group 是业务对象，不是 UI 分组，也不是题目节点别名。
- `ResponseAttributes` 是样本上下文，不进入业务 Group。
- 所有已确认复杂结构必须可表达：非连续字段组、路由分支、诊断分支、产品体验三级 Group、问卷版本生效差异。
- 数据库结构必须充分拟合 `docs/nps_business_data_model_review.md` 中定义的对象和约束。

### 3.2 工程目标

- 新 schema 自包含。导入完成后，CLI/API 查询只读数据库，不依赖运行时重新加载 YAML。
- 导入链路内部先构建 Python 领域对象，再落库，避免表结构反过来绑架业务模型。
- 查询必须容易实现：get parent group、get child group list、get group list by month、get group list by type、trace response。
- 第一阶段不改主 UI，但交付 UI 后续可直接依赖的只读 API。

## 4. 非目标

- 不改主 UI。
- 不接入 LLM 聚类。
- 不重写传统模型 Pipeline。
- 不做跨 Group taxonomy 同义归并。
- 不接 `4月总体`。
- 不保留 import run 账本。
- 不为了兼容旧 `initialize` 牺牲新模型设计。
- 不把 `NPS_SCORE` 拆成 `NPS_LIKE_SCORE`。所有 0-10 推荐/体验评分统一使用 `NPS_SCORE`，差异由 Group 层级、字段角色和分析上下文表达。

## 5. 总体架构

第一阶段采用“配置驱动业务事实层 + 领域对象先行”的混合路径：

```text
Excel + YAML
  -> Config Validator
  -> Domain Model Builder
     Response -> Attributes -> Group -> GroupField -> Answer
  -> Persistence Writer
     nps_business metadata + fact tables
  -> Inspection Service
     thin CLI + thin read-only API
```

### 5.1 YAML 是业务模型源头

YAML 定义 `90天NPS源数据` 的属性字段、Group 层级、Field 角色、路由规则、parser 和选项字典生成规则。业务 review 更新模型时优先改 YAML，而不是改散落在服务层的硬编码规则。

### 5.2 Python Domain Model 是中间验证层

导入器先在内存里构建 `BusinessModel` 和 `BusinessResponse`，执行完整性校验和路由计算，再写入数据库。这样可以保持领域模型清晰，并让测试直接验证对象构建结果。

### 5.3 `nps_business` 是查询事实层

Group、Field、Option、RouteRule、Response、Attribute、Reach State、Answer、Choice Item 全部落库。CLI/API 只读 `nps_business`，不需要重新解释 YAML。

## 6. Schema 设计

表分为四类：业务模型元数据、路由规则、样本事实、答案事实。

### 6.1 业务模型元数据

#### `nps_business.business_model`

```text
id
model_key
version
source_sheet_name
config_hash
```

语义：

- 表示一套业务模型配置。
- 第一阶段典型值为 `model_key=avatr_nps_90day`、`version=v1`、`source_sheet_name=90天NPS源数据`。
- `config_hash` 用于确认数据库元数据对应哪一版 YAML。

#### `nps_business.attribute_field`

```text
id
model_id
attribute_code
attribute_group
target_column
source_column_letter
source_column_index
source_column_name
parser_json
privacy_level
is_high_cardinality
ordinal
```

语义：

- 表达 `ResponseAttributes` 的字段定义。
- `attribute_group` 取值为 `submission / collection / profile`。
- `target_column` 对应 `response_attribute` 的结构化列，例如 `submitted_month`、`vehicle_model`。
- `privacy_level` 用于标记 `ip_address`、`customer_number` 等敏感或准识别字段。
- 属性字段不允许进入 `business_group`。

#### `nps_business.business_group`

```text
id
model_id
group_code
group_kind
name
business_domain
parent_group_id
parent_group_code
group_path_json
depth
ordinal
materialization_rule_json
```

语义：

- 表达业务 Group，而不是题目分组。
- 主层级字段是 `parent_group_id`，它自引用 `business_group.id`。
- `parent_group_code` 是配置审计字段，便于看 YAML 和数据库映射。
- `group_path_json` 和 `depth` 是查询辅助字段。
- `materialization_rule_json` 表达非普通题目直接生成的业务节点，例如产品体验 basis Group。

`group_kind` 采用 review 文档确认的 7 类：

```text
root
domain
routing_domain
conditional_domain
diagnostic_domain
product_attribute
product_attribute_basis
```

典型映射：

| group_kind | 典型 Group |
|---|---|
| `root` | 综合 |
| `domain` | 销售服务、交付服务、品牌形象、产品体验 |
| `routing_domain` | 售后服务 |
| `conditional_domain` | 维保服务、售后支持服务 |
| `diagnostic_domain` | 产品质量、实际质量问题、质量担忧 |
| `product_attribute` | 整体造型设计、续航补能、空间舒适体验等 |
| `product_attribute_basis` | 续航、能耗、充电体验、手机APP远控等 |

#### `nps_business.group_field`

```text
id
model_id
group_id
field_code
field_collection
field_role
question_intent
answer_type
source_sheet_name
source_column_letter
source_column_index
source_column_name
parser_json
semantic_boundary_json
ordinal
```

语义：

- 表达 Group 下的业务字段。
- `field_collection` 对齐对象模型中的集合属性：

```text
nps
recommendation_reasons
improvement_opportunities
subjective_feedbacks
routing_questions
diagnostic_fields
judgment_basis
```

- `field_role` 表达字段队形：

```text
nps
recommendation_reason_text
recommendation_reason_enum_array
improvement_opportunity_enum_array
subjective_feedback_text
routing_single_enum
resolution_status_single_enum
quality_issue_text
quality_concern_text
judgment_basis_enum_array
dissatisfaction_feedback_text
```

- `question_intent` 表达题目用途：

```text
nps
recommendation_reason
improvement_opportunity
subjective_feedback
routing
resolution_status
quality_issue_text
quality_concern_text
judgment_basis
dissatisfaction_feedback
```

- `answer_type` 取值：

```text
NPS_SCORE
TEXT
SINGLE_ENUM
ENUM_ARRAY
```

字段识别必须使用 `source_sheet_name + source_column_letter + source_column_index + source_column_name + field_role`，不能只依赖题干文本。

#### `nps_business.field_option`

```text
id
field_id
option_code
raw_option_value
normalized_option_value
display_label
taxonomy_code
is_other
ordinal
```

语义：

- 每个 `group_field` 有独立 option dictionary。
- `taxonomy_code` 第一阶段只预留，不做同义归并。
- `raw_option_value` 必须保留源表原始值。
- `display_label` 可用于修正展示问题，例如源表缺右括号的选项。

### 6.2 路由规则

#### `nps_business.route_rule`

```text
id
model_id
owner_group_id
source_field_id
rule_code
survey_version_scope
effective_from
effective_to
condition_json
confidence
evidence_json
```

语义：

- 表达售后服务、产品质量、产品体验 basis 等触达规则。
- `survey_version_scope / effective_from / effective_to` 用于表达问卷版本和生效时间差异。
- `condition_json` 支持 equals、contains、score range、date range 等条件。
- `evidence_json` 记录 review 或数据核验依据。

#### `nps_business.route_rule_target`

```text
id
route_rule_id
target_group_id
effect
state_reason_code
```

语义：

- `effect` 取值为 `trigger / skip`。
- 每条规则可触发或跳过多个目标 Group。

### 6.3 样本事实

#### `nps_business.response`

```text
id
survey_dispatch_id
source_file_name
source_file_sha256
source_sheet_name
source_row_no
raw_payload_json
```

语义：

- 单份回收问卷样本。
- `survey_dispatch_id` 来自 `问卷下发ID`，是全局唯一自然主键。
- `SourceID` 不作为 response 主键字段，作为外部来源属性保留在属性 JSON。
- `raw_payload_json` 保留原始行。

约束：

- `survey_dispatch_id` 非空且唯一。
- upsert 以 `survey_dispatch_id` 为准。

#### `nps_business.response_attribute`

```text
response_id
submitted_at
submitted_month
triggered_at
answer_duration_seconds
ip_address
platform_type
region
city
store
vehicle_model
gender
age
customer_number
raw_attributes_json
```

语义：

- 表达 `ResponseAttributes`。
- `submitted_month` 是月份主轴。
- `ip_address`、`customer_number` 是敏感或准识别字段，后续 API/导出需控制。
- `raw_attributes_json` 保留全部原始属性，包括 `SourceID`。

#### `nps_business.response_group_state`

```text
response_id
group_id
reach_state
answer_state
trigger_rule_id
reason_json
```

语义：

- 表达某个 response 对某个 Group 的触达和作答状态。
- 支撑按月、按类型、按层级统计 Group 覆盖情况。

`reach_state` 取值：

```text
reached
not_reached
not_applicable
unknown
```

`answer_state` 取值：

```text
answered
partial
unanswered
no_answer_fields
```

#### `nps_business.response_field_state`

```text
response_id
field_id
state
reason_json
```

语义：

- 表达字段层面的触达和作答事实。
- 用于区分题目未生效、路由未触达、触达但未答、源表缺列等情况。

`state` 取值：

```text
answered
reached_unanswered
not_reached
not_in_version
source_missing
```

### 6.4 答案事实

#### `nps_business.answer`

```text
id
response_id
group_id
field_id
answer_type
raw_value
normalized_value
numeric_value
text_value
single_option_id
```

语义：

- 统一保存所有字段类型的答案。
- `raw_value` 永远保留原始单元格值。
- `numeric_value` 用于 `NPS_SCORE`。
- `text_value` 用于文本字段。
- `single_option_id` 用于 `SINGLE_ENUM`。
- `ENUM_ARRAY` 的原始字符串保存在 `raw_value`，拆分项进入 `answer_choice_item`。

#### `nps_business.answer_choice_item`

```text
id
answer_id
option_id
raw_option_value
normalized_option_value
ordinal
```

语义：

- 表达多选题拆分项。
- 支撑提及率、共现、one-hot、产品体验 basis materialization。

## 7. 业务模型拟合

### 7.1 Response 与属性

`问卷下发ID` 进入 `response.survey_dispatch_id`，不进入 `group_field`，也不生成答案事实。

三组样本属性进入 `response_attribute`：

| 属性组 | 字段 |
|---|---|
| submission | `submitted_at`、`submitted_month`、`triggered_at` |
| collection | `answer_duration_seconds`、`ip_address`、`platform_type` |
| profile | `region`、`city`、`store`、`vehicle_model`、`gender`、`age`、`customer_number` |

这些字段用于过滤、分层、控制变量、原始数据定位和下载，不参与 Group 层级。

### 7.2 综合 Group

`综合` 是唯一 root Group。`B/C/D/E` 同属该 Group：

| 列 | 字段角色 |
|---|---|
| B | `nps` |
| C | `recommendation_reason_text` |
| D | `recommendation_reason_enum_array` |
| E | `improvement_opportunity_enum_array` |

`C/D` 共同属于推荐原因集合，但分析时按 `TEXT` 和 `ENUM_ARRAY` 分流。

### 7.3 销售服务与交付服务

销售服务 `F/G/H/I`、交付服务 `J/K/L/M` 都是 `综合` 的子 Group，且保持同一对象队形：

```text
nps
recommendation_reasons
improvement_opportunities
subjective_feedbacks
```

销售和交付的子域评分仍使用 `NPS_SCORE`，不新增 `NPS_LIKE_SCORE`。

### 7.4 售后服务路由

`售后服务` 是 `routing_domain`，自身包含路由题 `N`：

```text
N = 请问您是否有进店做过维保服务？
```

子 Group：

- `维保服务`，`conditional_domain`，字段 `O/P/Q/R`。
- `售后支持服务`，`conditional_domain`，字段 `S/T/U/V`。

关键规则：

- `N=否`：触达售后支持服务，跳过维保服务。
- `N=是` 旧版本：触达维保服务，跳过售后支持服务。
- `N=是` 新版本：同时触达维保服务和售后支持服务。

这些规则必须写入 `route_rule` 和 `route_rule_target`，并物化到 `response_group_state` 与 `response_field_state`。不能只靠空值动态猜测。

### 7.5 品牌形象非连续字段组

`品牌形象` 是 `综合` 的子 Group，字段不连续：

| 列 | 字段角色 |
|---|---|
| BQ | `nps` |
| W | `recommendation_reason_enum_array` |
| X | `improvement_opportunity_enum_array` |
| Y | `subjective_feedback_text` |

字段绑定必须依赖列字母、列序、原始列名和 field role，不能依赖物理连续区间。

`BQ` 在历史月份中逐步出现。早期空值应能被标为 `not_in_version` 或与版本生效规则相关，而不是简单解释为漏答。

### 7.6 产品质量诊断分支

`产品质量` 是 `综合` 下的 `diagnostic_domain`，由综合提升机会 `E contains 质量表现` 及问卷版本、综合评分规则触发。它没有独立 NPS，不允许伪造 `Group.NPS`。

字段：

| 列 | Group | 字段角色 |
|---|---|---|
| Z | 产品质量 | `routing_single_enum` |
| AA | 实际质量问题 | `resolution_status_single_enum` |
| AB | 实际质量问题 | `quality_issue_text` |
| AC | 质量担忧 | `quality_concern_text` |

分支：

- `Z=个人车辆遇到质量问题`：触达实际质量问题，字段 `AA/AB`。
- `Z=没遇到过质量问题，但担心产品质量`：触达质量担忧，字段 `AC`。

`AB` 与 `AC` 是两个不同文本语义边界，后续 LLM 不得混跑。

### 7.7 产品体验三级 Group

`产品体验` 是 `综合` 的子 Group，父级字段不连续：

| 列 | 字段角色 |
|---|---|
| AD | `nps` |
| BR | `recommendation_reason_enum_array` |
| BS | `improvement_opportunity_enum_array` |

产品体验下挂 8 个 `product_attribute` Group：

1. 整体造型设计：`AE/AF/AG`
2. 续航补能：`AH/AI/AJ`
3. 空间舒适体验：`AK/AL/AM`
4. 驾驶体验：`AN/AO/AP`
5. 内外饰品质：`AQ/AR/AS`
6. 智能空间：`AT/AU/AV`
7. 辅助驾驶：`AW/AX/AY`
8. 健康安全：`AZ/BA/BB`

每个属性 Group 的队形为：

```text
nps
judgment_basis_enum_array
dissatisfaction_feedback_text
```

判断依据字段 `AF/AI/AL/AO/AR/AU/AX/BA` 的选项物化为第三级 `product_attribute_basis` Group。basis Group 没有独立评分，使用父属性评分上下文和被选中样本集合。

## 8. YAML 配置

第一阶段使用单个配置文件：

```text
configs/nps_business/avatr_90day_v1.yaml
```

### 8.1 模型与身份

```yaml
model:
  model_key: avatr_nps_90day
  version: v1
  source_sheet_name: 90天NPS源数据

identity:
  survey_dispatch_id:
    source_column_letter: A
    source_column_name: 问卷下发ID
    required: true
    unique: true
```

### 8.2 属性

```yaml
attributes:
  submission:
    submitted_at: { column: BD, parser: datetime }
    submitted_month: { column: BE, parser: month, primary_period: true }
    triggered_at: { column: BI, parser: datetime }

  collection:
    answer_duration_seconds: { column: BF, parser: number }
    ip_address: { column: BG, parser: text, privacy_level: sensitive }
    platform_type: { column: BH, parser: single_enum }

  profile:
    region: { column: BJ, parser: single_enum }
    city: { column: BK, parser: single_enum }
    store: { column: BL, parser: single_enum }
    vehicle_model: { column: BM, parser: single_enum }
    gender: { column: BN, parser: single_enum, nullable: true }
    age: { column: BO, parser: integer, nullable: true }
    customer_number:
      column: BT
      parser: identifier
      privacy_level: quasi_identifier
      high_cardinality: true
```

### 8.3 Group 与字段

配置直接表达业务对象，而不是 Excel 物理结构。示例：

```yaml
groups:
  - group_code: overall
    name: 综合
    group_kind: root
    business_domain: 综合
    fields:
      - field_code: overall_nps
        field_collection: nps
        field_role: nps
        answer_type: NPS_SCORE
        column: B
      - field_code: overall_recommendation_reason_text
        field_collection: recommendation_reasons
        field_role: recommendation_reason_text
        answer_type: TEXT
        column: C
      - field_code: overall_recommendation_reason_options
        field_collection: recommendation_reasons
        field_role: recommendation_reason_enum_array
        answer_type: ENUM_ARRAY
        column: D
        parser: { split_by: "," }
      - field_code: overall_improvement_opportunities
        field_collection: improvement_opportunities
        field_role: improvement_opportunity_enum_array
        answer_type: ENUM_ARRAY
        column: E
        parser: { split_by: "," }
```

### 8.4 路由

```yaml
routes:
  - rule_code: after_sales_no_maintenance
    owner_group: after_sales
    source_field: has_maintenance_visit
    condition: { equals: "否" }
    trigger: [after_sales_support]
    skip: [maintenance_service]

  - rule_code: quality_actual_issue
    owner_group: product_quality
    source_field: product_quality_reason
    condition: { equals: "个人车辆遇到质量问题" }
    trigger: [actual_quality_issue]
    skip: [quality_concern]
```

售后与产品质量中存在问卷版本差异，配置必须能表达 `survey_version_scope`、`effective_from`、`effective_to` 或等价规则。

### 8.5 产品体验 basis Group

basis Group 应显式配置稳定 `group_code`，并由 validator 对照 Excel 抽取值：

```yaml
materialized_basis_groups:
  source_field: endurance_judgment_basis
  parent_group: endurance_recharge
  groups:
    - group_code: endurance_range
      option_value: 续航
      name: 续航
    - group_code: endurance_energy_consumption
      option_value: 能耗
      name: 能耗
```

## 9. Domain Model Builder

内存对象分两层。

### 9.1 `BusinessModel`

```text
BusinessModel
- model_key
- version
- attribute_fields
- groups
- fields
- options
- route_rules
```

职责：

- 从 YAML 和 Excel header 构建业务模型。
- 生成稳定的 Group、Field、Option、RouteRule 对象。
- 校验层级、字段角色、路由目标、选项物化规则。

### 9.2 `BusinessResponse`

```text
BusinessResponse
- survey_dispatch_id
- attributes
- group_states
- field_states
- answers
```

职责：

- 从一行 Excel 构建单份回收问卷样本。
- 计算所有 Group 的 reach state。
- 计算字段状态。
- 解析 score、text、single enum、enum array。
- 生成多选拆分项。

## 10. 配置校验器

配置校验器必须在导入前运行。

### 10.1 源表拟合校验

- 必须找到 `90天NPS源数据`。
- 每个配置字段必须同时校验列字母、列序、原始列名。
- 允许表头重名，但字段必须由 `column_letter + column_index + column_name + field_role` 唯一定位。
- `问卷下发ID` 必须存在、非空、全局唯一。

### 10.2 业务对象图校验

- `business_group.group_code` 全局唯一。
- 只能有一个 `root` Group：`综合`。
- `parent_group_code` 必须存在，不能形成环。
- `group_kind` 必须属于 7 个确认类型。
- 已确认 Group 必须全部覆盖。

### 10.3 字段语义校验

- `field_collection / field_role / question_intent / answer_type` 必须匹配。
- `nps` 字段只能是 `NPS_SCORE`。
- `recommendation_reason_text` 必须是 `TEXT`。
- `recommendation_reason_enum_array / improvement_opportunity_enum_array / judgment_basis_enum_array` 必须是 `ENUM_ARRAY` 且有拆分 parser。
- `routing_single_enum / resolution_status_single_enum` 必须是 `SINGLE_ENUM`。
- Group 可以没有 `nps`，例如产品质量和 basis Group；但不能伪造评分。

### 10.4 路由与物化校验

- `route_rule.source_field` 必须存在。
- `trigger / skip` 的目标 Group 必须存在。
- 售后服务必须能表达旧/新问卷版本下 `N=是` 对 `售后支持服务` 的不同触达规则。
- 产品质量必须表达 `综合.ImprovementOpportunities contains 质量表现` 以及后续 `Z -> AA/AB 或 AC` 的分支。
- 产品体验 basis Group 必须绑定到父属性的 `judgment_basis_enum_array` 选项。

### 10.5 属性与隐私校验

- `ResponseAttributes` 不允许进入 `business_group`。
- `ip_address / customer_number` 必须标记为敏感或准识别字段。
- 高基数字段默认不得进入后续模型输入或 LLM 上下文。

## 11. 导入语义

### 11.1 `business-init`

`business-init` 是新主入口，只读取 `90天NPS源数据`。

```bash
uv run nps business-init --reset --config configs/nps_business/avatr_90day_v1.yaml
```

模式：

- `--reset`：清空或重建 `nps_business`，然后全量导入。
- upsert：按 `survey_dispatch_id` 全局唯一；若已存在该 response，删除并重建它的 group state、field state、answer、choice item。

第一阶段不保留 import run 账本。命令输出和测试承担导入过程反馈。

### 11.2 落库顺序

1. 读取 Excel header 与行数据。
2. 读取 YAML。
3. 严格校验配置。
4. 构建 `BusinessModel`。
5. 写入 metadata：business model、attribute fields、groups、fields、options、route rules。
6. 对每一行构建 `BusinessResponse`。
7. upsert response 与 attributes。
8. 删除并重建该 response 的 group state、field state、answer、choice item。
9. 批量提交。

## 12. CLI 与 API Inspection

### 12.1 CLI

```bash
uv run nps business-validate-config --config configs/nps_business/avatr_90day_v1.yaml
uv run nps business-init --reset --config configs/nps_business/avatr_90day_v1.yaml
uv run nps business-inspect months
uv run nps business-inspect groups --month 2026-04
uv run nps business-inspect group --group 产品体验 --month 2026-04
uv run nps business-inspect fields --group 续航补能
uv run nps business-inspect responses --month 2026-04 --group 产品质量 --state reached
uv run nps business-inspect trace --survey-dispatch-id <id>
```

### 12.2 API

```text
GET /api/business/months
GET /api/business/groups?month=2026-04
GET /api/business/groups?kind=product_attribute
GET /api/business/groups/{group_id}
GET /api/business/groups/{group_id}/children
GET /api/business/groups/{group_id}/parent
GET /api/business/groups/{group_id}/fields
GET /api/business/groups/{group_id}/responses?month=2026-04&state=reached
GET /api/business/responses/{survey_dispatch_id}/trace
```

这些入口返回核验事实，而不是 UI 大屏结论：

- Group 路径、类型、父子关系。
- Group 在月份下的 reached / not_reached / answered / partial 统计。
- Field 的列字母、列序、原始列名、role、answer type。
- Answer 的原始值、标准化值、多选拆分项。
- Response trace：样本属性、原始行定位、触达状态、字段状态、答案事实。

## 13. 关键查询

### 13.1 子 Group

```sql
select *
from nps_business.business_group
where parent_group_id = :group_id
order by ordinal;
```

### 13.2 父 Group

```sql
select parent.*
from nps_business.business_group child
join nps_business.business_group parent
  on parent.id = child.parent_group_id
where child.id = :group_id;
```

### 13.3 按类型查 Group

```sql
select *
from nps_business.business_group
where group_kind = :kind
order by group_path_json, ordinal;
```

### 13.4 按月份查 Group

```sql
select
  g.id,
  g.group_code,
  g.name,
  g.group_kind,
  g.group_path_json,
  count(*) filter (where s.reach_state = 'reached') as reached_count,
  count(*) filter (where s.answer_state in ('answered', 'partial')) as answered_count
from nps_business.business_group g
left join nps_business.response_group_state s on s.group_id = g.id
left join nps_business.response_attribute a on a.response_id = s.response_id
where a.submitted_month = :month
group by g.id
order by g.group_path_json, g.ordinal;
```

实际实现时应保留无样本 Group。若需要显示全量 Group，即使当月无 response，也应把月份过滤放到聚合条件或子查询里，避免 left join 被 where 条件收窄。

## 14. 测试与验收

### 14.1 配置校验测试

- 列字母、列名、列序错配会失败。
- Group 环会失败。
- 路由目标不存在会失败。
- 属性字段误挂 Group 会失败。
- `问卷下发ID` 缺失或重复会失败。
- `nps` 字段配置为非 `NPS_SCORE` 会失败。
- 多选字段缺 parser 会失败。

### 14.2 导入事实测试

- response 数等于 8601。
- `survey_dispatch_id` 非空且唯一。
- `问卷下发ID` 不出现在 `group_field`。
- 样本属性进入 `response_attribute`。
- 综合 `B/C/D/E` 同属综合 Group。
- 销售 `F/G/H/I` 同属销售服务 Group。
- 交付 `J/K/L/M` 同属交付服务 Group。
- 品牌形象 `W/X/Y/BQ` 非连续字段被同一 Group 聚合。
- 售后 `N` 路由生成维保/售后支持触达状态。
- 产品质量 `Z/AA/AB/AC` 分支状态正确。
- 产品体验 8 个属性 Group 全部生成。
- 产品体验 basis Group 全部生成。
- 多选题原始值和拆分项都可追溯。

### 14.3 查询能力测试

- 可查 parent group。
- 可查 child group list。
- 可按 `group_kind` 查列表。
- 可按 `submitted_month` 查 Group 覆盖统计。
- 可 trace 单个 `survey_dispatch_id` 到原始行、属性、Group、Field、Answer。
- 可查某个 Group 的字段列表，且包含列字母、列序、原始列名。

## 15. 后续 UI 交接

第一阶段完成后，UI 改造应以 `nps_business` 的只读 API 为准，而不是再从旧 `core.question_node` 推断业务结构。

后续 UI 的主要接入点：

- 月份列表：`response_attribute.submitted_month`
- Group 树：`business_group.parent_group_id / group_path_json`
- Group 能力：`group_kind + group_field.field_collection`
- 原始追溯：`response + response_attribute + answer + answer_choice_item`
- 触达解释：`response_group_state + response_field_state + route_rule`
- 工作台下钻：`group_id -> children / fields / responses / trace`

本设计交付的是可被 UI 直接相信的业务事实层。UI 不再承担“猜结构”的职责。
