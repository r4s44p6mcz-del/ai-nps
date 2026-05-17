# NPS 业务与数据模型重审记录

日期：2026-05-17  
状态：讨论工作稿  
目的：记录用户逐领域梳理的业务对象、字段含义、对象关系和数据建模约束，作为后续数据库、分析 Pipeline、前端工作台与 Harness 设计的共同依据。

## 记录原则

- 原始数据事实优先：保留 Excel 原始列名、列序、列字母和原始值。
- 面向对象建模优先：把问卷理解为 `Response -> Group -> Field/Question -> Answer` 的对象结构，而不是孤立列集合。
- 分析口径显式化：本系统不区分 `NPS_SCORE` 与 `NPS_LIKE_SCORE`，所有 0-10 推荐/体验评分统一视作 `NPS_SCORE`；差异由 Group 层级、业务域、题目角色和分析上下文表达。
- 重名列必须可治理：当多个源列使用相同题干时，不得只用题干作为唯一键，必须结合列序、列字母、字段角色和答案类型。
- 规范字段建模以第一个 sheet `90天NPS源数据` 为准；`4月总体` 只作为月度数据集成员关系和重复性校验，不作为字段位置定义依据。
- 本文先记录业务模型判断；最终库表、API 和 UI 命名可在后续设计中再统一。

## 1. 样本唯一主键

### 1.1 原始字段

| Excel 列 | 原始列名 | 业务含义 | 建议系统字段 |
|---|---|---|---|
| A | 问卷下发ID | 原始数据中每个下发/回收样本的唯一主键 | `survey_dispatch_id` |

### 1.2 业务判断

`问卷下发ID` 是本项目原始数据中每个样本的唯一键值。每一次问卷下发/回收样本都应有唯一的 `问卷下发ID`。

该字段应被视为样本事实层的自然主键，而不是普通 profile 字段。

### 1.3 数据模型含义

建议在标准化样本表中保留：

```text
Response
- response_id: 系统内部代理主键，可选
- survey_dispatch_id: 原始问卷下发ID，唯一、非空
- raw_payload: 原始行 JSON
- dataset_memberships: 所属数据集，例如 90天源数据、某月总体
```

建模约束：

- `survey_dispatch_id` 必须建立唯一约束，至少在同一原始数据源/问卷版本范围内唯一。
- 若同一个样本同时出现在滚动源数据与月度子集中，应通过数据集成员关系复用同一业务样本，不应重复生成两个业务样本。
- 原始行仍需保留 `source_file`、`sheet_name`、`source_row_no`，用于审计和重跑导入。

### 1.4 样本属性组

除问卷业务 Group 外，源表还包含三组样本属性。这些字段不应挂入 `Group.ChildGroups`，而应建模为 `Response.Attributes`，用于样本切分、过滤、模型控制变量、原始数据回溯和下载。

建议对象模型：

```text
Response
- survey_dispatch_id: string
- attribute_groups:
  - SubmissionAttributes
  - CollectionAttributes
  - SampleProfileAttributes
```

#### 1.4.1 提交时间属性

| Excel 列 | 原始列名 | 建议系统字段 | 字段类型 | 非空数 | 业务含义 |
|---|---|---|---|---:|---|
| BD | 提交时间 | `submitted_at` | 时间 / `Datetime` | 8601 | 问卷提交时间，用于时间排序、版本判断、触达规则回溯 |
| BE | 提交月份 | `submitted_month` | 月份 / `Month` | 8601 | NPS 分析第一主轴，用于月度看板、趋势和 dataset membership |
| BI | 触发时间 | `triggered_at` | 时间 / `Datetime` | 8601 | 问卷触发时间，用于触发到提交间隔、批次和问卷版本判断 |

建模约束：

- `submitted_month` 是系统最重要的时间分区字段，所有 Dashboard、分析任务、LLM 运行和原始数据浏览都应能回到明确月份。
- `submitted_at` 用于精确排序、问卷版本切换点识别和质量追问/售后分支等路由规则反推。
- `triggered_at` 不等同于 `submitted_at`，两者可形成触发到提交延迟指标。

#### 1.4.2 作答采集属性

| Excel 列 | 原始列名 | 建议系统字段 | 字段类型 | 非空数 | 业务含义 |
|---|---|---|---|---:|---|
| BF | 答题时长 | `answer_duration_seconds` | 数值 / `Number` | 8601 | 作答耗时，用于问卷质量审计、异常样本识别 |
| BG | IP地址 | `ip_address` | 文本 / `Text` | 8601 | 作答网络来源，用于审计和异常排查 |
| BH | 平台类型 | `platform_type` | 单选 / `SingleEnum` | 7697 | 作答终端类型，用于渠道差异和问卷体验质量分析 |

`BH` 平台类型当前取值：

| 平台类型 | 样本数 |
|---|---:|
| Android | 4694 |
| iOS | 2952 |
| Linux | 19 |
| Windows | 18 |
| Mac OS | 14 |

建模约束：

- `answer_duration_seconds` 可进入问卷质量审计，例如极短时长、异常长时长、低有效开放题率等。
- `ip_address` 属于敏感/准识别信息，默认不作为模型特征暴露；若用于探索或导出，应有权限控制、脱敏或哈希策略。
- `platform_type` 可以作为分层过滤和问卷体验偏差诊断维度，但不属于业务体验 Group。

#### 1.4.3 样本画像与组织属性

| Excel 列 | 原始列名 | 建议系统字段 | 字段类型 | 非空数 | 业务含义 |
|---|---|---|---|---:|---|
| BJ | 大区 | `region` | 单选 / `SingleEnum` | 8601 | 区域组织维度，用于区域看板、分层分析 |
| BK | 城市 | `city` | 单选 / `SingleEnum` | 8601 | 城市维度，用于地域分层 |
| BL | 门店 | `store` | 单选 / `SingleEnum` | 8601 | 门店维度，用于门店表现、服务链路复核 |
| BM | 车型 | `vehicle_model` | 单选 / `SingleEnum` | 8601 | 车型维度，用于车型体验差异分析 |
| BN | 性别 | `gender` | 单选 / `SingleEnum` | 5908 | 用户画像维度，用于样本结构观察和分层 |
| BO | 年龄 | `age` | 数值 / `Number` | 5908 | 用户画像维度，可派生年龄段 |
| BT | 客户靓号 | `customer_number` | 标识 / `Identifier` | 8601 | 客户侧识别号，用于跨系统关联和原始数据追溯 |

关键取值概况：

| 字段 | distinct | 说明 |
|---|---:|---|
| BJ 大区 | 8 | 东南区、西南区、华东区、苏皖区、华南区、华北区、华中区、西北区 |
| BK 城市 | 192 | 城市粒度较细，适合过滤和下钻 |
| BL 门店 | 281 | 门店粒度较细，适合经营复核，不宜在低样本下直接排名 |
| BM 车型 | 6 | 主要车型为阿维塔07、阿维塔06、阿维塔12、阿维塔11，另有少量历史/特殊车型值 |
| BN 性别 | 2 | 男 4338，女 1570，存在缺失 |
| BO 年龄 | 62 | 建议派生年龄段用于看板展示 |
| BT 客户靓号 | 8009 | 高基数字段，主要用于追溯，不宜作为常规模型自变量 |

建模约束：

- `BJ/BK/BL` 是组织与门店维度，应支持 Dashboard 层层下钻，但需要小样本提示。
- `BM` 是车型维度，是 NPS 分析和产品体验分析的重要分层条件。
- `BN/BO` 是用户画像维度，只用于分层观察和控制变量，不应造成个人画像过度解释。
- `BT` 属于高基数客户标识，适合 join 和原始数据定位；默认不用于聚合看板、驱动模型或 LLM prompt 暴露。

## 2. 顶层 Group：综合

### 2.1 列范围

Excel `B/C/D/E` 四列共同构成一个完整的 Group。

该 Group 的业务领域为：`综合`。

该 Group 代表用户整体体验层面的 Relationship NPS，即用户对阿维塔整体体验的推荐意愿。

### 2.2 Group 对象定义

建议对象模型：

```text
Group
- name: 综合
- business_domain: 综合
- parent_group: null
- nps: NPSScoreField
- recommendation_reasons: RecommendationReasonField[]
- improvement_opportunities: ImprovementOpportunityField[]
- subjective_feedbacks: SubjectiveFeedbackField[]
- child_groups: Group[]
```

当前实例补充：

```text
Group(name=综合)
- parent_group: null
- subjective_feedbacks: []
- child_groups:
  - 销售服务
  - 交付服务
  - 售后服务
  - 品牌形象
  - 产品质量
  - 产品体验
```

字段命名说明：

- 用户原始表达中的 `RecommandReason` 建议在系统规范命名中修正为 `RecommendationReason`。
- `ImproveOpp` 建议补全为 `ImprovementOpportunity`；因该字段是多选数组，也可在集合语义中命名为 `ImprovementOpportunities`。
- 若后续为了兼容早期代码或用户术语，可以把 `RecommandReason`、`ImproveOpp` 作为 alias，而不是规范主字段名。

### 2.3 Group 字段映射

| Excel 列 | 原始列名 | Group 字段 | 字段类型 | 解析规则 | 业务含义 |
|---|---|---|---|---|---|
| B | 综合您的整体体验，您有多大可能推荐阿维塔？ | `Group.NPS` | `NPS_SCORE` | 0-10 分数 | 综合体验 Relationship NPS |
| C | 请填写您给出该分数的原因： | `Group.RecommendationReasons[0]` | 文本 / `Text` | 原样文本，清洗空值 | 用户对该推荐分数的自由文本原因 |
| D | 您觉得阿维塔的哪些方面值得推荐？ | `Group.RecommendationReasons[1]` | 多选 / `EnumArray` | `splitby(',')` | 用户对该推荐分数的枚举化原因 |
| E | 您认为阿维塔哪些方面提升后会增加您的推荐意愿？ | `Group.ImprovementOpportunities` | 多选 / `EnumArray` | `splitby(',')` | 提升后会增加推荐意愿的机会领域 |

### 2.4 关键建模约束

1. `B/C/D/E` 不应被建模为四个互不相关的扁平字段，而应被建模为 `综合 Group` 下的一组相关问题/答案字段。
2. `B` 是该 Group 的核心 NPS 评分字段，代表标准整体 Relationship NPS。
3. `C` 与 `D` 属于同一业务问题的两种采集形态，但字段类型不同、原始题干不同、数据语义侧重点不同：
   - `C` 是开放文本原因。
   - `D` 是枚举数组原因。
4. `C/D` 本质上是同一个推荐原因业务语义下的两类问卷题：
   - `C` 是主观题，后续进入文本清洗、LLM 语义聚类、证据抽取、原文引用和行动线索提取。
   - `D` 是选择题，后续进入选项字典治理、提及率统计、分群交叉、NPS 分组差异和结构化驱动分析。
5. 因此字段映射必须使用 `source_column_index` / `source_column_letter` / `field_role` / `answer_type` 联合识别，不能只依赖表头文本。
6. 后续分析方式应由字段类型驱动：字段类型不是展示属性，而是决定分析 Pipeline、可用模型、UI 组件和 Harness 输入边界的核心元数据。
7. `E` 不是推荐原因本身，而是“提升机会”字段，用于表达用户认为哪些方面改进后会提高推荐意愿。
8. `Group.ChildGroups` 当前已确认包含 `销售服务`、`交付服务`、`售后服务`、`品牌形象`、`产品质量`、`产品体验`，后续继续补充其他业务域。

## 3. 子 Group：销售服务

### 3.1 层级关系

`销售服务` 是 `综合` 的子 Group。

建议对象关系：

```text
Group(name=综合)
- child_groups:
  - Group(name=销售服务)
```

业务含义：

- `综合` 承担整体 Relationship NPS 的根指标角色。
- `销售服务` 是综合体验下的购车环节/销售服务子域。
- 后续分析中，`销售服务` 可以作为解释综合推荐意愿的子域变量，也可以单独展开其自身评分、优势原因、提升机会和主观反馈。
- 在本系统中，`销售服务` 的 0-10 评分同样使用 `NPS_SCORE` 类型；它与综合 NPS 的差异不通过字段类型区分，而通过 `parent_group=综合`、`business_domain=销售服务` 和分析上下文区分。

### 3.2 列范围

Excel `F/G/H/I` 四列共同构成 `销售服务` Group。

### 3.3 Group 对象定义

建议对象模型：

```text
Group
- name: 销售服务
- business_domain: 销售服务
- parent_group: 综合
- nps: NPSScoreField
- recommendation_reasons: RecommendationReasonField[]
- improvement_opportunities: ImprovementOpportunityField[]
- subjective_feedbacks: SubjectiveFeedbackField[]
- child_groups: Group[]
```

命名说明：

- `F` 列是销售服务子域评分，统一建模为 `Group.NPS`，字段类型为 `NPS_SCORE`。
- `G` 列是“体验较好导致愿意推荐”的选择题，语义上是销售服务的推荐原因；它的题目方向是正向/优势，但字段命名仍归入 `recommendation_reasons`，避免与综合 Group 使用不同队形。
- `H` 列是“体验提升后增加推荐意愿”的选择题，语义上是销售服务的提升机会。
- `I` 列是销售服务主观反馈，进入主观题/文本语义分析链路；因统一队形使用数组字段，记为 `subjective_feedbacks`。

### 3.4 Group 字段映射

| Excel 列 | 原始列名 | Group 字段 | 字段类型 | 解析规则 | 业务含义 |
|---|---|---|---|---|---|
| F | 销售服务 | `Group.NPS` | `NPS_SCORE` | 0-10 分数 | 销售服务子域评分 |
| G | 购车环节哪些方面体验较好，导致您愿意推荐? | `Group.RecommendationReasons` | 多选 / `EnumArray` | `splitby(',')` | 销售服务中体验较好、支撑推荐的结构化原因 |
| H | 购车环节哪些方面体验提升后，能增加您的推荐意愿? | `Group.ImprovementOpportunities` | 多选 / `EnumArray` | `splitby(',')` | 销售服务中提升后可增加推荐意愿的机会点 |
| I | 购车环节主观反馈 | `Group.SubjectiveFeedbacks` | 文本 / `Text` | 原样文本，清洗空值和占位提示 | 销售服务相关主观反馈与补充说明 |

### 3.5 关键建模约束

1. `销售服务` 必须作为 `综合.ChildGroups` 的子节点保存，而不是与综合完全割裂的并列指标。
2. `F` 是子域评分，但字段类型统一为 `NPS_SCORE`。后续可用于 NPS 分组、模块表现、与综合 NPS 的相关/驱动关系；不得另建 `NPS_LIKE_SCORE` 类型。
3. `G/H` 都是选择题，字段类型为 `EnumArray`，后续应进入选项字典、提及率、共现、分群交叉和结构化证据链。
4. `G` 与 `H` 的方向不同：
   - `G` 是推荐原因，题目方向为正向/优势：哪些购车环节体验较好，导致愿意推荐。
   - `H` 是改进/机会原因：哪些购车环节提升后，会增加推荐意愿。
5. `I` 是主观题，后续进入文本清洗、有效性判断、LLM 语义聚类、对象/阶段/情绪/严重度/需求抽取和原文证据引用。
6. `I` 中若出现“其他请备注”等占位文本，需要在文本清洗阶段识别；若占位文本后跟随真实反馈，应保留真实反馈部分，不能整格丢弃。
7. 所有 Group 的对象队形必须保持一致：`nps`、`recommendation_reasons`、`improvement_opportunities`、`subjective_feedbacks`、`child_groups` 不因业务域不同而改名。

### 3.6 销售服务分析链路影响

`销售服务` Group 后续至少支持三类分析：

| 字段 | 分析方向 | 典型问题 |
|---|---|---|
| `F` NPS 评分 | 模块表现、NPS 分布、与综合 NPS 的关系 | 销售服务是否拉动或拖累整体推荐意愿？ |
| `G/H` 选择题 | 选项提及率、优势/机会对比、分群差异、与评分/NPS 分组交叉 | 哪些销售服务因素是优势，哪些是提升机会？ |
| `I` 主观题 | LLM 语义聚类、证据抽取、行动线索 | 用户具体抱怨或表扬的是销售服务中的哪些对象和环节？ |

在证据合成层，`F/G/H/I` 应重新汇聚为 `销售服务` 的证据集合，用于支持销售服务相关 issue candidate 和后续行动建议。

## 4. 子 Group：交付服务

### 4.1 层级关系

`交付服务` 是 `综合` 的子 Group。

建议对象关系：

```text
Group(name=综合)
- child_groups:
  - Group(name=销售服务)
  - Group(name=交付服务)
```

业务含义：

- `交付服务` 是综合体验下的交车环节/交付服务子域。
- 后续分析中，`交付服务` 可以作为解释综合推荐意愿的子域变量，也可以单独展开其自身评分、推荐原因、提升机会和主观反馈。
- 在本系统中，`交付服务` 的 0-10 评分同样使用 `NPS_SCORE` 类型；它与综合 NPS 的差异不通过字段类型区分，而通过 `parent_group=综合`、`business_domain=交付服务` 和分析上下文区分。

### 4.2 列范围

Excel `J/K/L/M` 四列共同构成 `交付服务` Group。

### 4.3 Group 对象定义

建议对象模型：

```text
Group
- name: 交付服务
- business_domain: 交付服务
- parent_group: 综合
- nps: NPSScoreField
- recommendation_reasons: RecommendationReasonField[]
- improvement_opportunities: ImprovementOpportunityField[]
- subjective_feedbacks: SubjectiveFeedbackField[]
- child_groups: Group[]
```

命名说明：

- `J` 列是交付服务子域评分，统一建模为 `Group.NPS`，字段类型为 `NPS_SCORE`。
- `K` 列是“体验较好导致愿意推荐”的选择题，语义上是交付服务的推荐原因；它的题目方向是正向/优势，但字段命名仍归入 `recommendation_reasons`。
- `L` 列是“体验提升后增加推荐意愿”的选择题，语义上是交付服务的提升机会。
- `M` 列是交付服务主观反馈，进入主观题/文本语义分析链路；因统一队形使用数组字段，记为 `subjective_feedbacks`。

### 4.4 Group 字段映射

| Excel 列 | 原始列名 | Group 字段 | 字段类型 | 解析规则 | 业务含义 |
|---|---|---|---|---|---|
| J | 交付服务 | `Group.NPS` | `NPS_SCORE` | 0-10 分数 | 交付服务子域评分 |
| K | 交车环节哪些方面体验较好，导致您愿意推荐? | `Group.RecommendationReasons` | 多选 / `EnumArray` | `splitby(',')` | 交付服务中体验较好、支撑推荐的结构化原因 |
| L | 交车环节 哪些方面体验提升后，能增加您的推荐意愿? | `Group.ImprovementOpportunities` | 多选 / `EnumArray` | `splitby(',')` | 交付服务中提升后可增加推荐意愿的机会点 |
| M | 交车环节主观反馈 | `Group.SubjectiveFeedbacks` | 文本 / `Text` | 原样文本，清洗空值和占位提示 | 交付服务相关主观反馈与补充说明 |

### 4.5 关键建模约束

1. `交付服务` 必须作为 `综合.ChildGroups` 的子节点保存，与 `销售服务` 保持同一对象队形。
2. `J` 是子域评分，但字段类型统一为 `NPS_SCORE`。后续可用于 NPS 分组、模块表现、与综合 NPS 的相关/驱动关系；不得另建 `NPS_LIKE_SCORE` 类型。
3. `K/L` 都是选择题，字段类型为 `EnumArray`，后续应进入选项字典、提及率、共现、分群交叉和结构化证据链。
4. `K` 与 `L` 的方向不同：
   - `K` 是推荐原因，题目方向为正向/优势：哪些交车环节体验较好，导致愿意推荐。
   - `L` 是改进/机会原因：哪些交车环节提升后，会增加推荐意愿。
5. `M` 是主观题，后续进入文本清洗、有效性判断、LLM 语义聚类、对象/阶段/情绪/严重度/需求抽取和原文证据引用。
6. `M` 中若出现“其他请备注”等占位文本，需要在文本清洗阶段识别；若占位文本后跟随真实反馈，应保留真实反馈部分，不能整格丢弃。

### 4.6 交付服务分析链路影响

`交付服务` Group 后续至少支持三类分析：

| 字段 | 分析方向 | 典型问题 |
|---|---|---|
| `J` NPS 评分 | 模块表现、NPS 分布、与综合 NPS 的关系 | 交付服务是否拉动或拖累整体推荐意愿？ |
| `K/L` 选择题 | 选项提及率、优势/机会对比、分群差异、与评分/NPS 分组交叉 | 哪些交付服务因素是优势，哪些是提升机会？ |
| `M` 主观题 | LLM 语义聚类、证据抽取、行动线索 | 用户具体抱怨或表扬的是交付服务中的哪些对象和环节？ |

在证据合成层，`J/K/L/M` 应重新汇聚为 `交付服务` 的证据集合，用于支持交付服务相关 issue candidate 和后续行动建议。

## 5. 子 Group：售后服务（含跳转分支）

### 5.1 层级关系

`售后服务` 是 `综合` 的子 Group，但它自身不是简单四列队形，而是一个带路由题的业务域 Group。

建议对象关系：

```text
Group(name=综合)
- child_groups:
  - Group(name=销售服务)
  - Group(name=交付服务)
  - Group(name=售后服务)
    - routing_questions:
      - HasMaintenanceVisit
    - child_groups:
      - Group(name=维保服务)
      - Group(name=售后支持服务)
```

业务含义：

- `售后服务` 是综合体验下的售后业务域。
- `N` 列是售后业务域内的路由题，用于识别用户是否有进店维保经历。
- `O/P/Q/R` 四列构成一组，建模为 `维保服务` 子 Group，表达进店维保环节体验。
- `S/T/U/V` 四列构成另一组，建模为 `售后支持服务` 子 Group，表达更宽泛的售后支持体验。
- Excel 中 `O` 与 `S` 的表头分别为 `售后服务`、`售后服务_1`，这是源表为避免重名自动形成的列名；系统模型不应直接使用 `_1` 表达业务对象，应恢复为清晰的子 Group 名。

`O` 和 `S` 的差异不能仅靠表头判断：

| 字段组 | 分数字段 | 后续绑定字段 | 业务对象 |
|---|---|---|---|
| `O/P/Q/R` | `O = 售后服务` | `P/Q/R` 均指向“维保环节” | `维保服务` |
| `S/T/U/V` | `S = 售后服务_1` | `T/U/V` 均指向“售后环节” | `售后支持服务` |

因此 `O` 与 `S` 虽然都是 0-10 分数字段，且表头近似，但它们分别属于不同的答案组；不能把 `O` 与 `S` 合并为同一个 NPS 字段，也不能只用 `售后服务` / `售后服务_1` 作为业务命名。

### 5.2 路由题

| Excel 列 | 原始列名 | Group 字段 | 字段类型 | 解析规则 | 业务含义 |
|---|---|---|---|---|---|
| N | 请问您是否有进店做过维保服务？ | `Group.RoutingQuestions[0]` / `HasMaintenanceVisit` | 单选 / `SingleEnum` | `是` / `否` | 判断是否触达维保服务分支 |

路由题建模建议：

```text
RoutingQuestionField
- field_code: has_maintenance_visit
- source_column_letter: N
- source_column_name: 请问您是否有进店做过维保服务？
- answer_type: SINGLE_ENUM
- options: [是, 否]
- routes: RouteRule[]
```

### 5.3 跳转关系推断

基于 Excel 数据推断出的跳转关系：

| 条件 | `O-R` 维保服务 | `S-V` 售后支持服务 | 说明 |
|---|---|---|---|
| `N = 否` | 不触达 | 触达 | 用户没有进店维保经历，跳过维保环节，回答售后支持体验 |
| `N = 是`，旧问卷版本 | 触达 | 不触达 | 2025-09 到 2025-12 数据呈现该形态 |
| `N = 是`，新问卷版本 | 触达 | 触达 | 2026-02 起稳定呈现该形态，2026-04 当前月也符合 |

2026-01 是问卷版本切换期：`N=是` 样本中，`S-V` 从不触达切换为触达。数据上最后一个 `N=是` 且 `S-V` 不触达的提交时间为 `2026-01-16 08:34:09`，第一个 `N=是` 且 `S-V` 触达的提交时间为 `2026-01-16 10:06:29`。

因此售后服务不能只用一条静态跳转规则表示，必须引入问卷版本或生效时间：

```text
RouteRule
- survey_version_scope: old_after_sales
  condition: HasMaintenanceVisit == 是
  trigger: 维保服务
  skip: 售后支持服务

RouteRule
- survey_version_scope: current_after_sales
  condition: HasMaintenanceVisit == 是
  trigger:
    - 维保服务
    - 售后支持服务

RouteRule
- survey_version_scope: all_after_sales_versions
  condition: HasMaintenanceVisit == 否
  trigger: 售后支持服务
  skip: 维保服务
```

### 5.4 子 Group：维保服务

`维保服务` 是 `售后服务` 下的条件子 Group。它在用户回答 `N=是` 时触达。

建议对象模型：

```text
Group
- name: 维保服务
- business_domain: 售后服务
- parent_group: 售后服务
- trigger_condition: HasMaintenanceVisit == 是
- nps: NPSScoreField
- recommendation_reasons: RecommendationReasonField[]
- improvement_opportunities: ImprovementOpportunityField[]
- subjective_feedbacks: SubjectiveFeedbackField[]
- child_groups: Group[]
```

字段映射：

| Excel 列 | 原始列名 | Group 字段 | 字段类型 | 解析规则 | 业务含义 |
|---|---|---|---|---|---|
| O | 售后服务 | `Group.NPS` | `NPS_SCORE` | 0-10 分数 | 维保服务子域评分 |
| P | 维保环节哪些方面体验较好，导致您愿意推荐? | `Group.RecommendationReasons` | 多选 / `EnumArray` | `splitby(',')` | 维保环节体验较好、支撑推荐的结构化原因 |
| Q | 维保环节 哪些方面体验提升后，能增加您的推荐意愿？ | `Group.ImprovementOpportunities` | 多选 / `EnumArray` | `splitby(',')` | 维保环节提升后可增加推荐意愿的机会点 |
| R | 维保环节主观反馈 | `Group.SubjectiveFeedbacks` | 文本 / `Text` | 原样文本，清洗空值和占位提示 | 维保环节相关主观反馈 |

### 5.5 子 Group：售后支持服务

`售后支持服务` 是 `售后服务` 下的条件子 Group。它在 `N=否` 时触达；在当前问卷版本中，`N=是` 时也触达。

建议对象模型：

```text
Group
- name: 售后支持服务
- business_domain: 售后服务
- parent_group: 售后服务
- trigger_condition:
  - HasMaintenanceVisit == 否
  - current_after_sales version and HasMaintenanceVisit == 是
- nps: NPSScoreField
- recommendation_reasons: RecommendationReasonField[]
- improvement_opportunities: ImprovementOpportunityField[]
- subjective_feedbacks: SubjectiveFeedbackField[]
- child_groups: Group[]
```

字段映射：

| Excel 列 | 原始列名 | Group 字段 | 字段类型 | 解析规则 | 业务含义 |
|---|---|---|---|---|---|
| S | 售后服务_1 | `Group.NPS` | `NPS_SCORE` | 0-10 分数 | 售后支持服务子域评分 |
| T | 售后环节哪些方面体验较好，导致您愿意推荐? | `Group.RecommendationReasons` | 多选 / `EnumArray` | `splitby(',')` | 售后支持环节体验较好、支撑推荐的结构化原因 |
| U | 售后环节 哪些方面体验提升后，能增加您的推荐意愿？ | `Group.ImprovementOpportunities` | 多选 / `EnumArray` | `splitby(',')` | 售后支持环节提升后可增加推荐意愿的机会点 |
| V | 售后环节主观反馈 | `Group.SubjectiveFeedbacks` | 文本 / `Text` | 原样文本，清洗空值和占位提示 | 售后支持环节相关主观反馈 |

### 5.6 数据证据

售后分支推断依据：

| 数据集 | `N=否` | `N=是` | 关键观察 |
|---|---:|---:|---|
| `90天NPS源数据` | 5303 | 3298 | `N=否` 时 `O-R` 全部不触达、`S-V` 全部触达；`N=是` 时 `O-R` 全部触达，`S-V` 受问卷版本影响 |

`90天NPS源数据` 按提交月份拆分：

| 提交月份 | `N=否`：`O-R` 不触达 / `S-V` 触达 | `N=是`：仅 `O-R` 触达 | `N=是`：`O-R` 与 `S-V` 均触达 |
|---|---:|---:|---:|
| 2025-09 | 656 | 364 | 0 |
| 2025-10 | 935 | 505 | 0 |
| 2025-11 | 815 | 427 | 0 |
| 2025-12 | 558 | 416 | 0 |
| 2026-01 | 844 | 254 | 267 |
| 2026-02 | 594 | 0 | 425 |
| 2026-03 | 692 | 0 | 482 |
| 2026-04 | 184 | 0 | 140 |
| 2026-05 | 25 | 0 | 18 |

核验结果没有发现以下异常：

- `N=否` 但 `O-R` 有作答。
- `N=是` 但 `O-R` 未作答。

### 5.7 售后服务分析链路影响

售后服务分析不能把 `O-R` 与 `S-V` 直接合并为一个平铺模块。推荐做法：

- 在 `售后服务` 父 Group 上展示路由题分布：是否进店维保、触达样本量、各分支样本量。
- 在 `维保服务` 子 Group 上分析进店维保体验：维保 NPS、推荐原因、提升机会、主观反馈。
- 在 `售后支持服务` 子 Group 上分析售后支持体验：售后支持 NPS、推荐原因、提升机会、主观反馈。
- 在跨月趋势中按问卷版本解释 `N=是` 样本是否触达 `S-V` 的差异，避免把问卷结构变化误判为业务变化。
- 在原始数据浏览和 Harness 中保留 `response_node_state`：`triggered_answered`、`not_triggered`、`triggered_unanswered`，尤其要区分跳过空值和触达未答。

## 6. 子 Group：品牌形象（非连续字段组）

### 6.1 层级关系

`品牌形象` 是 `综合` 的子 Group。

与销售服务、交付服务不同，`品牌形象` 的字段在规范源表 `90天NPS源数据` 中不是连续排列：

```text
Group(name=综合)
- child_groups:
  - Group(name=品牌形象)
```

### 6.2 字段组结构

规范源表：`90天NPS源数据`

| Excel 列 | 原始列名 | Group 字段 | 字段类型 | 解析规则 | 业务含义 |
|---|---|---|---|---|---|
| BQ | 品牌形象 | `Group.NPS` | `NPS_SCORE` | 0-10 分数 | 品牌形象子域评分 |
| W | 您因为【品牌形象】愿意推荐的主要原因是？ | `Group.RecommendationReasons` | 多选 / `EnumArray` | `splitby(',')` | 因品牌形象愿意推荐的结构化原因 |
| X | 【品牌形象】哪些方面提升后会增加您的推荐意愿？ | `Group.ImprovementOpportunities` | 多选 / `EnumArray` | `splitby(',')` | 品牌形象提升后可增加推荐意愿的机会点 |
| Y | 品牌形象主观反馈 | `Group.SubjectiveFeedbacks` | 文本 / `Text` | 原样文本，清洗空值和占位提示 | 品牌形象相关主观反馈 |

建议对象模型：

```text
Group
- name: 品牌形象
- business_domain: 品牌形象
- parent_group: 综合
- nps: NPSScoreField
- recommendation_reasons: RecommendationReasonField[]
- improvement_opportunities: ImprovementOpportunityField[]
- subjective_feedbacks: SubjectiveFeedbackField[]
- child_groups: Group[]
```

### 6.3 关键建模约束

1. `品牌形象` 是非连续字段组：`W/X/Y` 在售后服务之后，`BQ` 在源表尾部，不能依赖连续列区间识别 Group。
2. `BP` 在 `90天NPS源数据` 中是 `SourceID`，不是品牌形象评分。品牌形象评分是 `BQ`。
3. `W/X/Y` 与 `BQ` 虽然物理位置相隔很远，但业务上属于同一个 `品牌形象` Group。
4. 字段映射必须以 `source_sheet_name + source_column_letter + source_column_index + source_column_name + field_role` 联合确定，不能假设同一 Group 的字段物理连续。
5. `品牌形象` 字段随问卷版本逐步出现：`W/X/Y` 从 2026-01 起已有作答，`BQ` 品牌形象评分从 2026-03 少量出现，2026-04 起在当前数据中完整出现。导入与分析时需要区分“字段不存在/未触达”与“字段存在但空值”。

### 6.4 数据证据

基于规范源表 `90天NPS源数据`：

| 字段 | 非空数 | 说明 |
|---|---:|---|
| W 品牌推荐原因 | 1711 | 多选枚举 |
| X 品牌提升机会 | 576 | 多选枚举 |
| Y 品牌主观反馈 | 145 | 文本 |
| BQ 品牌形象评分 | 387 | 0-10 NPS 评分 |

品牌形象评分 `BQ` 按提交月份的出现情况：

| 提交月份 | `BQ` 非空 | `BQ` 为空 |
|---|---:|---:|
| 2025-09 | 0 | 1020 |
| 2025-10 | 0 | 1440 |
| 2025-11 | 0 | 1242 |
| 2025-12 | 0 | 974 |
| 2026-01 | 0 | 1365 |
| 2026-02 | 0 | 1019 |
| 2026-03 | 20 | 1154 |
| 2026-04 | 324 | 0 |
| 2026-05 | 43 | 0 |

### 6.5 品牌形象分析链路影响

- 分析工作台不能只按连续列段构造问卷路径，必须支持非连续字段组。
- 品牌形象的评分、推荐原因、提升机会和主观反馈需要在业务对象层重新聚合。
- 跨月趋势必须感知品牌形象评分题的版本生效时间，避免把早期空值解释为低样本或未回答。
- `W/X/Y` 早于 `BQ` 出现，说明推荐原因/提升机会/主观反馈可以先于评分题存在；分析 Pipeline 需要允许一个 Group 暂时缺少 `nps` 字段。

## 7. 子 Group：产品质量（质量表现追问分支）

### 7.1 层级关系

`产品质量` 是 `综合` 的子 Group，对应综合提升机会中的 `质量表现` 追问分支。

它与 `产品体验` 相邻，但不是产品体验的一部分：

- `产品体验` 关注产品维度满意度、判断依据和不满意原因。
- `产品质量` 关注用户是否因质量表现而犹豫推荐，以及是“实际遇到质量问题”还是“未遇到但担心质量”。

建议对象关系：

```text
Group(name=综合)
- child_groups:
  - Group(name=产品质量)
    - route_source: 综合.ImprovementOpportunities contains 质量表现
    - child_groups:
      - Group(name=实际质量问题)
      - Group(name=质量担忧)
```

建议对象模型：

```text
Group
- name: 产品质量
- business_domain: 质量表现
- aliases:
  - 产品质量
  - 质量表现
- parent_group: 综合
- nps: null
- routing_questions: RoutingQuestionField[]
- subjective_feedbacks: SubjectiveFeedbackField[]
- child_groups: Group[]
```

### 7.2 字段组结构

规范源表：`90天NPS源数据`

`Z/AA/AB/AC` 四列共同构成 `产品质量` 追问分支：

| Excel 列 | 原始列名 | Group 字段 | 字段类型 | 解析规则 | 业务含义 |
|---|---|---|---|---|---|
| Z | 您因【产品质量】而犹豫推荐，是因为以下哪个因素？ | `Group.RoutingQuestions[0]` | 单选 / `SingleEnum` | 原样匹配选项 | 区分实际遇到质量问题，还是未遇到但担心质量 |
| AA | 您遇到的质量问题是否已经被解决？ | `ActualQualityIssue.ResolutionStatus` | 单选 / `SingleEnum` | 原样匹配选项 | 实际质量问题的解决状态 |
| AB | 请填写您遇到的质量问题 | `ActualQualityIssue.SubjectiveFeedbacks` | 文本 / `Text` | 原样文本，清洗空值 | 用户实际遇到的质量问题描述 |
| AC | 请填写您担心的质量问题 | `QualityConcern.SubjectiveFeedbacks` | 文本 / `Text` | 原样文本，清洗空值 | 用户未遇到但担心的质量风险描述 |

### 7.3 条件分支

`Z` 是该 Group 内部的路由题。

```text
RouteRule
- condition: 综合.ImprovementOpportunities contains 质量表现
- trigger: 产品质量
```

```text
RouteRule
- condition: 产品质量.Z = 个人车辆遇到质量问题
- trigger: 实际质量问题
- fields:
  - AA 质量问题解决状态
  - AB 遇到的质量问题文本
```

```text
RouteRule
- condition: 产品质量.Z = 没遇到过质量问题，但担心产品质量
- trigger: 质量担忧
- fields:
  - AC 担心的质量问题文本
```

当前数据还显示该追问分支存在问卷版本变化：

| 观察区间 | 触达条件 | 说明 |
|---|---|---|
| 2025-12 至 2026-01-06 17:51:15 左右 | 未触达 | 已有 `E` 包含 `质量表现` 的样本，但 `Z/AA/AB/AC` 为空 |
| 2026-01-06 19:05:17 至 2026-01-12 | `E` 包含 `质量表现`，且综合评分约为 0-8 | Detractor 与 Passive 均可能触达质量追问 |
| 2026-01-13 起 | `E` 包含 `质量表现`，且综合评分为 0-6 | 当前稳定规则更像只对 Detractor 触发质量追问 |

说明：

- 以上是基于现有数据反推的触达规则，应在问卷配置或问卷平台导出规则中进一步确认。
- 导入时不能简单用 `E contains 质量表现` 判断 `Z/AA/AB/AC` 是否应该非空；必须结合提交时间、问卷版本和综合评分。
- 对未触达样本应记录为 `not_triggered`，对触达但未作答样本才记录为 `triggered_unanswered`。

### 7.4 数据证据

基于规范源表 `90天NPS源数据`：

| 字段 | 非空数 | 说明 |
|---|---:|---|
| Z 产品质量犹豫原因 | 232 | 单选路由题 |
| AA 质量问题是否解决 | 145 | 仅在 `Z=个人车辆遇到质量问题` 时出现 |
| AB 遇到的质量问题 | 145 | 仅在 `Z=个人车辆遇到质量问题` 时出现 |
| AC 担心的质量问题 | 87 | 仅在 `Z=没遇到过质量问题，但担心产品质量` 时出现 |

`Z` 选项分布：

| Z 选项 | 样本数 | 后续字段 |
|---|---:|---|
| 个人车辆遇到质量问题 | 145 | `AA + AB` |
| 没遇到过质量问题，但担心产品质量 | 87 | `AC` |

`AA` 解决状态分布：

| AA 选项 | 样本数 |
|---|---:|
| 未解决 | 91 |
| 已解决，结果满意 | 29 |
| 已解决，结果不满意 | 25 |

触发关系核验：

- `Z` 非空的 232 个样本，`E` 均包含 `质量表现`。
- `Z` 非空的 232 个样本，`D` 均不包含质量相关推荐原因，说明它不是由“值得推荐原因”触发，而是由“提升机会/犹豫推荐原因”触发。
- `E` 包含 `质量表现` 的样本共 813 个，其中 232 个触达 `Z`，581 个未触达；差异来自问卷版本与综合评分路由。
- `Z=个人车辆遇到质量问题` 时，`AA/AB` 同时非空、`AC` 为空。
- `Z=没遇到过质量问题，但担心产品质量` 时，`AC` 非空、`AA/AB` 为空。

### 7.5 关键建模约束

1. `产品质量` 是 `综合` 下的独立诊断 Group，不归入 `产品体验`。
2. `产品质量` 没有独立 NPS 评分字段，不能伪造 `Group.NPS`；它的评分上下文来自 `综合.NPS`。
3. `Z` 是路由题，不是普通原因选择题。它把质量问题拆成“实际质量问题”和“质量担忧”两条业务路径。
4. `AA` 是解决状态单选题，应进入结构化状态统计，而不是文本聚类。
5. `AB/AC` 都是主观题，但语义不同：
   - `AB` 是已发生质量问题的事实描述，适合做对象、故障、严重度、解决状态和责任环节抽取。
   - `AC` 是质量担忧或风险预期，适合做风险主题、信任损耗和购买/推荐阻碍分析。
6. `E` 中的 `质量表现` 是进入该 Group 的上游触发线索；分析时可以把 `E -> 产品质量 -> 实际质量问题/质量担忧` 串成完整路径。
7. 问卷版本变化必须进入 `RouteRule`，否则会把早期未触达样本误判为漏答。

### 7.6 产品质量分析链路影响

- 产品质量不能按服务类四列队形分析，因为它没有自己的 NPS、推荐原因、提升机会、主观反馈四件套。
- 质量问题应以“触发样本集合 + 分支类型 + 解决状态 + 文本证据”的方式分析。
- `AA` 可直接形成质量闭环指标：未解决率、已解决满意率、已解决不满意率。
- `AB/AC` 应分别进入 LLM 语义聚类，不能混成一个文本池：
  - `AB` 聚类实际质量故障或体验缺陷。
  - `AC` 聚类质量担忧、可靠性顾虑和信任问题。
- 前端展示时，应从综合提升机会中的 `质量表现` 下钻到产品质量分支，再进入实际问题或担忧问题证据。

## 8. 子 Group：产品体验（三级 Group）

### 8.1 层级关系

`产品体验` 是 `综合` 的子 Group。根据规范源表 `90天NPS源数据` 的 `AD-BS` 列，它不是简单的两层结构，而是三级 Group：

1. 第一层：`产品体验` 父 Group。
2. 第二层：8 个产品属性 Group。
3. 第三层：各产品属性下的“判断依据”选项 Group。

第三层 Group 来自 `AF/AI/AL/AO/AR/AU/AX/BA` 这些“基于哪些内容做出上述判断”的多选字段。它们不是普通展示选项，而是产品体验下钻时的稳定业务子域，例如 `产品体验 > 续航补能 > 续航`、`产品体验 > 智能空间 > 手机APP远控`。

建议对象关系：

```text
Group(name=综合)
- child_groups:
  - Group(name=产品体验)
    - child_groups:
      - Group(name=整体造型设计)
        - child_groups:
          - Group(name=外观造型)
          - Group(name=内饰造型)
      - Group(name=续航补能)
        - child_groups:
          - Group(name=续航)
          - Group(name=能耗)
          - Group(name=充电体验)
          - Group(name=车辆对外放电体验)
      - Group(name=空间舒适体验)
        - child_groups:
          - Group(name=人机操作舒适性-静态)
          - Group(name=上下车体验)
          - Group(name=座椅体验)
          - Group(name=乘坐空间)
          - Group(name=空调体验)
          - Group(name=储物空间)
      - Group(name=驾驶体验)
        - child_groups:
          - Group(name=驾驶基础品质)
          - Group(name=人机操作舒适性-动态)
          - Group(name=车内静音效果)
          - Group(name=行驶舒适性)
          - Group(name=驾乘视野)
          - Group(name=操控稳定性体验)
          - Group(name=制动体验)
          - Group(name=动力体验)
          - Group(name=转向体验)
      - Group(name=内外饰品质)
        - child_groups:
          - Group(name=内饰品质)
          - Group(name=外观品质)
          - Group(name=操作品质)
      - Group(name=智能空间)
        - child_groups:
          - Group(name=手机APP远控)
          - Group(name=电器硬件体验)
          - Group(name=声音交互体验)
          - Group(name=UI/UX)
          - Group(name=视觉交互)
          - Group(name=地图导航)
          - Group(name=屏幕交互体验)
          - Group(name=多元场景使用体验)
          - Group(name=生态互联体验)
          - Group(name=OTA升级体验)
      - Group(name=辅助驾驶)
        - child_groups:
          - Group(name=行车辅助体验)
          - Group(name=泊车辅助体验)
      - Group(name=健康安全)
        - child_groups:
          - Group(name=主动安全)
          - Group(name=被动安全)
          - Group(name=健康体验)
```

### 8.2 父 Group 字段结构

规范源表：`90天NPS源数据`

`产品体验` 父 Group 本身也是非连续字段组：

| Excel 列 | 原始列名 | Group 字段 | 字段类型 | 解析规则 | 业务含义 |
|---|---|---|---|---|---|
| AD | 产品体验 | `Group.NPS` | `NPS_SCORE` | 0-10 分数 | 产品体验父级评分 |
| BR | 您因为【产品体验】愿意推荐的主要原因是？ | `Group.RecommendationReasons` | 多选 / `EnumArray` | `splitby(',')` | 因产品体验愿意推荐的结构化原因 |
| BS | 您认为【产品体验】哪些方面提升后会增加您的推荐意愿？ | `Group.ImprovementOpportunities` | 多选 / `EnumArray` | `splitby(',')` | 产品体验提升后可增加推荐意愿的机会点 |

建议对象模型：

```text
Group
- name: 产品体验
- business_domain: 产品体验
- parent_group: 综合
- nps: NPSScoreField
- recommendation_reasons: RecommendationReasonField[]
- improvement_opportunities: ImprovementOpportunityField[]
- subjective_feedbacks: SubjectiveFeedbackField[]
- child_groups: Group[]
```

### 8.3 产品属性 Group 字段结构

产品体验下的 8 个属性 Group 不完全沿用“推荐原因/提升机会”的字段语义，而是采用“评分 + 判断依据 + 不满意开放题”队形：

```text
ProductAttributeGroup
- nps: NPSScoreField
- judgment_basis: EnumArrayField
- dissatisfaction_feedbacks: SubjectiveFeedbackField[]
- child_groups: ProductAttributeBasisGroup[]
```

字段映射：

| 子 Group | NPS 评分列 | 判断依据列 | 不满意开放题列 |
|---|---|---|---|
| 整体造型设计 | AE `您对“整体造型设计”是否满意（含外饰、内饰）?` | AF `针对“整体造型设计”，您是基于哪些内容做出上述判断` | AG `您认为“整体造型设计”哪些方面让您不满意？（开放题）` |
| 续航补能 | AH `您对“续航补能”是否满意？` | AI `针对“续航补能”，您是基于下面的哪些内容做出上述判断` | AJ `您认为“续航补能”哪些方面让您不满意？` |
| 空间舒适体验 | AK `您对“空间舒适体验”是否满意？` | AL `针对“空间舒适体验”，您是基于哪些内容做出上述判断` | AM `您认为“空间舒适体验”哪些方面让您不满意？` |
| 驾驶体验 | AN `您对“驾驶体验”是否满意？` | AO `针对“驾驶体验”，您是基于下面的哪些内容做出上述判断` | AP `您认为“驾驶体验”哪些方面让您不满意？` |
| 内外饰品质 | AQ `您对“内外饰品质”是否满意？` | AR `针对“内外饰品质”，您是基于哪些内容做出上述判断` | AS `您认为“内外饰品质”哪些方面让您不满意？` |
| 智能空间 | AT `您对“智能空间”是否满意？` | AU `针对“智能空间”，您是基于下面的哪些内容做出上述判断` | AV `您认为“智能空间”哪些方面让您不满意？` |
| 辅助驾驶 | AW `您对“辅助驾驶”是否满意？` | AX `针对“辅助驾驶”，您是基于下面的哪些内容做出上述判断` | AY `您认为“辅助驾驶”哪些方面让您不满意？` |
| 健康安全 | AZ `您对“健康安全”是否满意？` | BA `针对“健康安全”，您是基于下面的哪些内容做出上述判断` | BB `您认为“健康安全”哪些方面让您不满意？` |

### 8.4 第三级 Group：产品属性判断依据

第三级 Group 由第二层属性 Group 的“判断依据”多选字段物化而来。它们没有独立评分列，但可以继承父属性 Group 的评分上下文，并通过“是否被勾选”形成可分析样本集合。

建议对象模型：

```text
ProductAttributeBasisGroup
- name: string
- business_domain: 产品体验
- parent_group: ProductAttributeGroup
- selected_by: JudgmentBasisField contains option_value
- nps_context: parent_group.nps
- evidence_fields:
  - parent_group.judgment_basis
  - parent_group.dissatisfaction_feedbacks
- child_groups: []
```

第三级选项字典基于 `90天NPS源数据` 自动抽取，当前结果如下：

| 第二层属性 Group | 判断依据列 | 第三级 Group / 选项字典 |
|---|---|---|
| 整体造型设计 | AF | 外观造型；内饰造型 |
| 续航补能 | AI | 续航；能耗；充电体验；车辆对外放电体验 |
| 空间舒适体验 | AL | 人机操作舒适性-静态（包含硬件开关使用体验、屏幕观看角度、车窗、儿童锁等；上下车体验（包含开门体验、关门体验、上下车便利性、离车告别等）；座椅体验（视觉触觉感知体验、操作调节及进出便利性、舒适性、功能体验等）；乘坐空间（一/二/三排空间）；空调体验（空调制冷制热效果、调节控制体验、智能化体验等）；储物空间 |
| 驾驶体验 | AO | 驾驶基础品质（包含起步体验、加减速体验、能量回收、驾驶模式等）；人机操作舒适性-动态（包含内外后视镜、方向盘、换挡、动态座椅体验）；车内静音效果(包含路噪、风噪、车体隔音、电机啸叫、增程器噪音等)；行驶舒适性（日常驾驶中对车辆震动、颠簸的整体感受）；驾乘视野（包括驾驶视野、乘员视野、炫目反光、夜间灯光视野等）；操控稳定性体验（转向、变道及过弯时车辆响应的整体感受）；制动体验（车辆减速、停车及特殊情况制动时的整体感受）；动力体验；转向体验 |
| 内外饰品质 | AR | 内饰品质；外观品质；操作品质（包含内外饰零件操作便利性、声音品质、力量反馈等） |
| 智能空间 | AU | 手机APP远控（APP解锁和锁车、开门或升降窗、开空调或备车，距离感应解锁和锁车，哨兵，APP查看车辆状态）；电器硬件体验（屏幕、灯光、音响、香氛、EC天幕等电器）；声音交互体验（智能语音交互）；UI/UX（车机界面美观性、便捷性、使用交互体验）；视觉交互（包含人脸识别、监测、手势控制、拍照、录像、遗留监测等）；地图导航；屏幕交互体验（功能、文字等）；多元场景使用体验（情景世界）；生态互联体验（车机与手机互联）；OTA升级体验 |
| 辅助驾驶 | AX | 行车辅助体验；泊车辅助体验 |
| 健康安全 | BA | 主动安全(包含盲区监测、主动刹车、前后向制动预警、主动刹车、哨兵模式等)；被动安全（包含安全认证等级、气囊、车身结构等相关安全性）；健康体验（包含求助、逃生、车内空气质量等健康体验） |

说明：

- `AL` 中 `人机操作舒适性-静态（包含硬件开关使用体验、屏幕观看角度、车窗、儿童锁等` 的源表值当前缺少右括号，应在选项字典治理时补齐标准展示名，同时保留原始值。
- 第三级 Group 的 `selected_by` 是多选字段中的某个选项，不应被误建成独立问卷题。
- 第三级 Group 的样本口径是“父属性题已触达，且判断依据字段包含该选项”的响应集合。
- 第三级 Group 的问题证据主要来自对应属性的不满意开放题，例如 `续航补能 > 续航` 的文本证据来自 `AJ`，再由 LLM 或规则进一步判定是否真正指向“续航”。

### 8.5 关键建模约束

1. `产品体验` 父 Group 字段不连续：`AD` 是父级评分，`BR/BS` 是父级推荐原因和提升机会。
2. `AE-BB` 是产品体验的属性下钻区间，由 8 个第二层产品属性 Group 和其下第三级判断依据 Group 共同组成。
3. 产品属性 Group 的第二列是“判断依据”，不是推荐原因；第三列是“不满意开放题”，不是普通主观反馈。需要在 `field_role` / `question_intent` 中单独表达。
4. `Z/AA/AB/AC` 是邻近的产品质量/质量表现字段，不属于 `产品体验` Group，已作为独立的 `产品质量` 诊断 Group 建模。
5. 父级 `BR/BS` 的选项值直接引用 8 个产品属性维度，因此可以作为父级产品体验与子维度之间的结构化桥梁。
6. `AF/AI/AL/AO/AR/AU/AX/BA` 的枚举选项需要物化为第三级业务 Group，同时仍保留原始多选答案事实。
7. 第三级 Group 没有独立 NPS 字段，不应伪造分数；其分析分数来自父属性 Group 的 NPS 上下文和被选中样本集合。

### 8.6 数据证据

基于规范源表 `90天NPS源数据`：

| 字段 | 非空数 | 说明 |
|---|---:|---|
| AD 产品体验评分 | 8601 | 父级 0-10 NPS 评分 |
| BR 产品体验推荐原因 | 256 | 多选枚举，选项为产品属性维度 |
| BS 产品体验提升机会 | 131 | 多选枚举，选项为产品属性维度 |
| AE 整体造型设计评分 / AF 判断依据 / AG 不满意开放题 | 8601 / 8595 / 751 | 判断依据选项 2 个 |
| AH 续航补能评分 / AI 判断依据 / AJ 不满意开放题 | 8595 / 8583 / 2979 | 判断依据选项 4 个 |
| AK 空间舒适体验评分 / AL 判断依据 / AM 不满意开放题 | 8583 / 8577 / 2050 | 判断依据选项 6 个 |
| AN 驾驶体验评分 / AO 判断依据 / AP 不满意开放题 | 8577 / 8570 / 1758 | 判断依据选项 9 个 |
| AQ 内外饰品质评分 / AR 判断依据 / AS 不满意开放题 | 8570 / 8566 / 949 | 判断依据选项 3 个 |
| AT 智能空间评分 / AU 判断依据 / AV 不满意开放题 | 8566 / 8556 / 1811 | 判断依据选项 10 个 |
| AW 辅助驾驶评分 / AX 判断依据 / AY 不满意开放题 | 8556 / 8551 / 1771 | 判断依据选项 2 个 |
| AZ 健康安全评分 / BA 判断依据 / BB 不满意开放题 | 8551 / 8549 / 887 | 判断依据选项 3 个 |

父级 `BR/BS` 选项情况：

| 字段 | 主维度选项 | 备注 |
|---|---|---|
| BR 产品体验推荐原因 | 整体造型设计、续航补能、空间舒适体验、驾驶体验、内外饰品质、智能空间、辅助驾驶、健康安全 | 另有少量 `其他请备注...` 混写值，需治理为 `其他` + 文本备注 |
| BS 产品体验提升机会 | 整体造型设计、续航补能、空间舒适体验、驾驶体验、内外饰品质、智能空间、辅助驾驶、健康安全 | 另有少量 `其他请备注...` 混写值，需治理为 `其他` + 文本备注 |

### 8.7 产品体验分析链路影响

- 产品体验父 Group 可用于整体产品体验表现、与综合 NPS 的关系、父级推荐原因/提升机会统计。
- 8 个产品属性 Group 用于第二层下钻，每个 Group 都有评分、判断依据和不满意文本证据。
- 判断依据选项应作为第三级 Group，用于更细颗粒度的问题定位和证据归集。
- 产品体验下钻不能只展示续航补能；必须覆盖整体造型设计、续航补能、空间舒适体验、驾驶体验、内外饰品质、智能空间、辅助驾驶、健康安全。
- 属性子 Group 的开放题是“不满意开放题”，LLM 语义聚类时应按负向问题线索处理，而不是按普通主观反馈做情绪全量分类。
- 父级 `BR/BS` 可以与子维度评分、判断依据、不满意文本交叉，用于判断哪些产品维度既是推荐原因，又是提升机会或负向证据集中点。
- 第三级 Group 应支持选项提及率、低分集中度、与开放题主题的交叉，以及跨月同义项治理。

## 9. 面向对象模型草案

### 9.1 Response

```text
Response
- survey_dispatch_id: string
- attributes: ResponseAttributes
- groups: Group[]
- raw_payload: object
- dataset_context: DatasetContext[]
```

`Response` 是单份回收问卷样本。它持有多个业务 Group，其中 `综合` 是顶层 Group 之一，也是整体推荐意愿的入口。

`attributes` 是样本级属性，不属于问卷业务 Group，但为所有分析提供共同上下文。

### 9.2 ResponseAttributes

```text
ResponseAttributes
- submission: SubmissionAttributes
- collection: CollectionAttributes
- profile: SampleProfileAttributes
```

```text
SubmissionAttributes
- submitted_at: datetime
- submitted_month: month
- triggered_at: datetime
```

```text
CollectionAttributes
- answer_duration_seconds: number
- ip_address: string
- platform_type: string
```

```text
SampleProfileAttributes
- region: string
- city: string
- store: string
- vehicle_model: string
- gender: string | null
- age: integer | null
- customer_number: string
```

属性建模约束：

- `ResponseAttributes` 用于过滤、分层、控制变量、原始数据定位和下载，不作为 `Group` 节点参与问卷层级。
- 敏感/准识别字段包括 `ip_address`、`customer_number`，应控制权限和导出脱敏策略。
- 高基数字段如 `customer_number`、`ip_address` 默认不进入驱动模型和 LLM prompt。

### 9.3 Group

```text
Group
- group_code: string
- group_kind: root | domain | routing_domain | conditional_domain | diagnostic_domain | product_attribute | product_attribute_basis
- name: string
- business_domain: string
- parent_group_code: string | null
- nps: NPSScoreField | null
- recommendation_reasons: RecommendationReasonField[]
- improvement_opportunities: ImprovementOpportunityField[]
- subjective_feedbacks: SubjectiveFeedbackField[]
- routing_questions: RoutingQuestionField[]
- child_groups: Group[]
- fields: GroupField[]
- materialization_rule: object | null
```

`Group` 是问卷业务领域对象，不只是 UI 分组。它承担以下职责：

- 组织同一业务领域下的 NPS 评分、推荐原因、改进机会和主观反馈。
- 表达父子层级，例如综合下面可以挂载销售服务、交付服务、售后服务、品牌形象、产品质量、产品体验等子 Group。
- 表达条件路由，例如售后服务下根据是否进店维保触达不同子 Group。
- 表达诊断分支，例如产品质量由综合提升机会中的 `质量表现` 触发，再按实际质量问题或质量担忧分流。
- 表达产品体验三级下钻，例如产品体验下挂载整体造型设计、续航补能、空间舒适体验等属性 Group，再由判断依据选项物化为第三级 Group。
- 作为分析路径中的业务节点：月份 -> Group -> 字段/问题 -> 答案 -> 证据 -> 问题候选。

`materialization_rule` 用于表达非普通问卷题直接生成的业务节点：

- 售后条件 Group：由路由题答案和问卷版本规则决定是否触达。
- 产品质量诊断 Group：由 `综合.ImprovementOpportunities contains 质量表现`、综合评分和问卷版本共同决定是否触达。
- 产品属性判断依据 Group：由父属性 Group 的判断依据多选字段中是否包含某个选项决定是否进入该 Group 样本集合。

### 9.4 GroupField

```text
GroupField
- field_code: string
- field_role: string
- source_sheet_name: string
- source_column_letter: string
- source_column_index: integer
- source_column_name: string
- answer_type: NPS_SCORE | TEXT | SINGLE_ENUM | ENUM_ARRAY
- question_intent: nps | recommendation_reason | improvement_opportunity | subjective_feedback | routing | resolution_status | quality_issue_text | quality_concern_text | judgment_basis | dissatisfaction_feedback | null
- parser: object
```

当前涉及的 `field_role`：

| field_role | 含义 |
|---|---|
| `nps` | Group 的 0-10 NPS 评分，综合与子 Group 均使用该角色 |
| `recommendation_reason_text` | 推荐分数原因，自由文本 |
| `recommendation_reason_enum_array` | 推荐分数原因，枚举数组 |
| `improvement_opportunity_enum_array` | 提升后会增加推荐意愿的机会，多选枚举数组 |
| `subjective_feedback_text` | 子 Group 主观反馈，自由文本 |
| `routing_single_enum` | 路由题，用于决定后续节点触达 |
| `resolution_status_single_enum` | 质量问题解决状态，单选枚举 |
| `quality_issue_text` | 已发生质量问题描述，自由文本 |
| `quality_concern_text` | 未发生但担心的质量问题描述，自由文本 |
| `judgment_basis_enum_array` | 产品属性判断依据，多选枚举数组；同时作为产品体验第三级 Group 的选择器 |
| `dissatisfaction_feedback_text` | 不满意开放题，负向问题线索文本 |

说明：

- `field_role` 负责保持对象队形一致。
- `question_intent` 或等价元数据负责表达题目方向，例如 `G` 列是正向推荐原因，`H` 列是提升机会。
- 不通过新增 `NPS_LIKE_SCORE`、`PositiveReasonField` 等类型表达这些差异。

### 9.5 RoutingQuestionField

```text
RoutingQuestionField
- field_code: string
- source_column_letter: string
- source_column_index: integer
- source_column_name: string
- answer_type: SINGLE_ENUM
- options: string[]
- route_rules: RouteRule[]
```

```text
RouteRule
- survey_version_scope: string
- condition_json: object
- trigger_group_codes: string[]
- skip_group_codes: string[]
```

路由题不应只存为普通单选答案，还必须生成每个响应在下游节点上的触达状态。

### 9.6 Group 类型与四类工作台能力

当前系统中，`Group` 建议分为 7 种。`ResponseAttributes` 不是 Group，而是所有 Group 共享的样本属性上下文。

| group_kind | 典型实例 | 核心含义 |
|---|---|---|
| `root` | 综合 | 整体 Relationship NPS 根节点，是全局分析入口和主要 outcome |
| `domain` | 销售服务、交付服务、品牌形象、产品体验父 Group | 有独立业务域语义，通常有 NPS、推荐原因、提升机会、主观反馈中的若干字段 |
| `routing_domain` | 售后服务 | 自身主要承担路由/容器作用，通过路由题触达下游条件 Group |
| `conditional_domain` | 维保服务、售后支持服务 | 在某个路由条件下触达的业务域 Group，通常有自己的 NPS 与原因字段 |
| `diagnostic_domain` | 产品质量、实际质量问题、质量担忧 | 由上游选项或路由触发的诊断分支，通常没有独立 NPS，以问题状态和文本证据为核心 |
| `product_attribute` | 整体造型设计、续航补能、空间舒适体验、驾驶体验等 | 产品体验下的属性评分 Group，包含评分、判断依据、不满意开放题 |
| `product_attribute_basis` | 续航、能耗、充电体验、手机APP远控等 | 由产品属性判断依据选项物化出来的第三级 Group，本身没有独立评分 |

通用原则：

- 不同 Group 的指标不能强行拉平成同一口径；先看 `group_kind`，再决定看板、模型、LLM 和数据探索能力。
- 上下级关联首先是结构路径与样本集合关系，不是简单数值加总。`综合.NPS` 不是子 Group NPS 的平均值。
- 有独立评分的 Group 可以进入驱动模型；没有独立评分的 Group 只能以路由状态、选项选择、解决状态、文本主题等方式进入模型。
- LLM 的最小调用单元应是“一个月份 + 一个 Group + 一个文本字段/文本语义边界”，避免把不同类型文本混入同一个 prompt。

#### 9.6.1 数据看板

| group_kind | 指标展示 | 上下级关联 |
|---|---|---|
| `root` | 样本量、Promoter/Passive/Detractor、NPS、95% CI、月度趋势、综合推荐原因/提升机会、开放题有效率 | 作为全局 outcome；展示子 Group 的表现、样本覆盖、与综合 NPS 的关联强弱 |
| `domain` | Group NPS、样本量、NPS 分布、推荐原因提及率、提升机会提及率、主观反馈量、低样本提示 | 与父 Group 比较表现差异；展示该 Group 对父级/综合 NPS 的相关性、驱动贡献和证据覆盖 |
| `routing_domain` | 路由题分布、触达样本量、未触达样本量、各条件子 Group 样本量、问卷版本切换提示 | 不展示伪造 NPS；向下展示各分支表现，向上说明哪些样本进入了该业务域路径 |
| `conditional_domain` | 分支内 NPS、样本量、推荐原因、提升机会、主观反馈量、触达率 | 指标必须标注触达口径；与同一父路由下其他分支比较时要提示样本选择差异 |
| `diagnostic_domain` | 触发率、分支占比、状态分布、未解决率、文本问题量、严重问题数、关联综合 NPS 分布 | 从上游触发字段下钻，例如 `综合.E=质量表现 -> 产品质量`；使用父级评分作为上下文，不展示自身 NPS |
| `product_attribute` | 属性评分、低分率、判断依据提及率、不满意开放题量、属性间排行、月度趋势 | 与 `产品体验` 父 Group 和 `综合` 关联；展示该属性是否为推荐原因、提升机会或低分集中点 |
| `product_attribute_basis` | 被选中样本量、选中率、父属性评分上下文、低分集中度、相关文本证据量 | 从产品属性 Group 下钻；使用父属性评分和开放题作为上下文，不展示独立 NPS |

#### 9.6.2 数据分析

| group_kind | 可作为模型对象 | 驱动力与共线性处理 |
|---|---|---|
| `root` | 主要作为 outcome：综合 NPS、Promoter/Detractor、综合低分 | 不作为普通 driver；用于定义目标变量、分群标签和全局基线 |
| `domain` | 可作为 driver 或中间 outcome：Group NPS、原因选项、提升机会选项、文本主题 | 使用相关分析、回归、Elastic Net、树模型/SHAP、Shapley、IPA；对多选原因做 one-hot，并用 VIF/相关聚类识别共线性 |
| `routing_domain` | 路由答案、触达状态、分支进入状态 | 适合做选择效应、样本覆盖和路径差异分析；不直接做连续评分驱动模型 |
| `conditional_domain` | 分支内 NPS、原因选项、提升机会选项、文本主题 | 只在触达样本内建模；跨分支比较要控制选择偏差，模型输出必须标注 `triggered_sample_only` |
| `diagnostic_domain` | 触发状态、分支类型、解决状态、LLM 主题、严重度 | 适合 logistic/分类模型、lift、未解决率分析、文本主题对 Detractor 的关联；没有独立评分，不进入 VIF 的连续评分组 |
| `product_attribute` | 属性评分、判断依据选项、不满意主题 | 可作为产品体验与综合 NPS 的 driver；多属性评分之间容易共线，需做 VIF、相关聚类、降维或正则化 |
| `product_attribute_basis` | 判断依据 one-hot、选项共现、选项关联文本主题 | 适合做低分 lift、共现网络、正则化模型和 SHAP；由于多选项强共线，不单独做普通 OLS 解释 |

模型输出需要统一进入 Harness，至少记录输入样本口径、目标变量、特征集、过滤条件、缺失处理、模型参数、VIF/共线性诊断、结果限制和可回溯数据。

#### 9.6.3 AI 洞察

| group_kind | LLM 输入边界 | 典型输出 |
|---|---|---|
| `root` | 综合文本原因 `C`，以及必要时综合枚举原因/提升机会作为上下文 | 综合推荐/不推荐主题、跨域问题候选、原文证据、行动线索 |
| `domain` | 当前 Group 的主观反馈、推荐原因文本/枚举、提升机会枚举；不同字段按类型分开处理 | 主题、对象、旅程阶段、情绪、严重度、需求、证据片段、行动建议 |
| `routing_domain` | 通常不直接跑文本聚类；聚合下游条件 Group 的 LLM 结果 | 路由路径洞察、分支差异摘要、问卷触达异常说明 |
| `conditional_domain` | 分支内主观反馈与原因字段，必须携带路由条件和触达样本口径 | 分支特有问题、服务环节对象、正负体验主题、证据和行动线索 |
| `diagnostic_domain` | 按分支拆开：实际质量问题 `AB` 与质量担忧 `AC` 不能混跑；`AA` 解决状态作为上下文 | 已发生问题主题、风险担忧主题、严重度、解决状态影响、责任对象、闭环建议 |
| `product_attribute` | 单个产品属性的不满意开放题，携带评分和判断依据选项 | 属性问题主题、具体部件/功能对象、严重度、用户需求、可执行产品改进线索 |
| `product_attribute_basis` | 父属性开放题中过滤出选择了该判断依据的样本，携带 basis 选项值 | 更细颗粒度的主题证据；需标注文本可能同时涉及其他 basis，置信度要保守 |

LLM 输出结构建议保持统一：

```text
LLMInsight
- group_path
- source_text_field
- sample_scope
- topic
- subtopic
- object
- journey_stage
- sentiment
- severity
- user_need
- evidence_snippets
- action_hint
- confidence
- taxonomy_status
```

#### 9.6.4 数据探索

| group_kind | 原始数据展示 | 下载口径 |
|---|---|---|
| `root` | 展示 `A/B/C/D/E`、样本属性、所有子 Group 摘要、原始行定位 | 按月份/筛选条件下载综合长表或宽表 |
| `domain` | 展示当前 Group 字段、父 Group 字段、样本属性、相关子 Group 摘要 | 下载当前 Group 宽表、字段长表、选项拆分表、文本证据表 |
| `routing_domain` | 展示路由题、`response_node_state`、触达/未触达/未回答状态、下游分支字段 | 下载路由路径表、分支触达表、问卷版本审计表 |
| `conditional_domain` | 展示触达样本内的评分、原因、机会、文本，并保留父路由答案 | 下载分支样本表，必须包含触达条件和父 Group 路径 |
| `diagnostic_domain` | 展示上游触发字段、路由答案、状态字段、分支文本、综合评分上下文 | 下载诊断分支表、状态统计表、文本证据表 |
| `product_attribute` | 展示属性评分、判断依据原始多选、拆分选项、不满意文本、产品体验父字段 | 下载属性宽表、判断依据 one-hot 表、属性文本证据表 |
| `product_attribute_basis` | 展示选中该 basis 的样本、父属性评分、父属性开放题、其他共选 basis | 下载 basis 样本表、共现表、关联文本证据表 |

数据探索必须始终保留：

- `survey_dispatch_id`
- `source_file / sheet_name / source_row_no`
- `group_path`
- `source_column_letter / source_column_name`
- `answer_raw`
- `answer_normalized`
- `ResponseAttributes`
- `response_node_state`

## 10. 数据入库映射含义

### 10.1 建议标准化落点

| 业务对象 | 建议落点 | 说明 |
|---|---|---|
| `问卷下发ID` | `nps_response.survey_dispatch_id` | 样本自然主键 |
| BD 列提交时间 | `nps_response_attribute.submitted_at` | 样本提交时间 |
| BE 列提交月份 | `nps_response_attribute.submitted_month` | 月份主轴与数据集分区 |
| BI 列触发时间 | `nps_response_attribute.triggered_at` | 问卷触发时间 |
| BF 列答题时长 | `nps_response_attribute.answer_duration_seconds` | 作答质量审计字段 |
| BG 列 IP 地址 | `nps_response_attribute.ip_address` | 敏感审计字段，导出需脱敏/权限控制 |
| BH 列平台类型 | `nps_response_attribute.platform_type` | 作答终端维度 |
| BJ/BK/BL 大区/城市/门店 | `nps_response_attribute.region/city/store` | 组织与门店分层维度 |
| BM 列车型 | `nps_response_attribute.vehicle_model` | 车型分层维度 |
| BN/BO 性别/年龄 | `nps_response_attribute.gender/age` | 用户画像分层维度 |
| BT 列客户靓号 | `nps_response_attribute.customer_number` | 客户标识，默认不进模型和 LLM prompt |
| `综合 Group` | `nps_question_group` 或等价 Group 表 | 业务领域分组 |
| B 列 NPS | `nps_question_node` + `nps_answer_score` | 标准整体 NPS 评分 |
| C 列文本原因 | `nps_question_node` + `nps_answer_text` | 开放文本证据来源 |
| D 列枚举原因 | `nps_question_node` + `nps_answer_choice` | 多选原因，按选项拆分 |
| E 列提升机会 | `nps_question_node` + `nps_answer_choice` | 多选机会领域，按选项拆分 |
| `销售服务 Group` | `nps_question_group` 或等价 Group 表 | `综合` 的子业务领域 |
| F 列销售服务评分 | `nps_question_node` + `nps_answer_score` | 子域 0-10 NPS 评分 |
| G 列购车环节体验较好原因 | `nps_question_node` + `nps_answer_choice` | 多选推荐原因，按选项拆分 |
| H 列购车环节提升机会 | `nps_question_node` + `nps_answer_choice` | 多选提升机会，按选项拆分 |
| I 列购车环节主观反馈 | `nps_question_node` + `nps_answer_text` | 销售服务开放文本证据来源 |
| `交付服务 Group` | `nps_question_group` 或等价 Group 表 | `综合` 的子业务领域 |
| J 列交付服务评分 | `nps_question_node` + `nps_answer_score` | 子域 0-10 NPS 评分 |
| K 列交车环节体验较好原因 | `nps_question_node` + `nps_answer_choice` | 多选推荐原因，按选项拆分 |
| L 列交车环节提升机会 | `nps_question_node` + `nps_answer_choice` | 多选提升机会，按选项拆分 |
| M 列交车环节主观反馈 | `nps_question_node` + `nps_answer_text` | 交付服务开放文本证据来源 |
| `售后服务 Group` | `nps_question_group` 或等价 Group 表 | `综合` 的子业务领域，带路由题 |
| N 列是否进店维保 | `nps_question_node` + `nps_answer_choice` + `nps_response_node_state` | 售后服务路由题 |
| `维保服务 Group` | `nps_question_group` 或等价 Group 表 | `售后服务` 的条件子 Group |
| O 列维保服务评分 | `nps_question_node` + `nps_answer_score` | 条件子域 0-10 NPS 评分 |
| P 列维保环节体验较好原因 | `nps_question_node` + `nps_answer_choice` | 多选推荐原因，按选项拆分 |
| Q 列维保环节提升机会 | `nps_question_node` + `nps_answer_choice` | 多选提升机会，按选项拆分 |
| R 列维保环节主观反馈 | `nps_question_node` + `nps_answer_text` | 维保服务开放文本证据来源 |
| `售后支持服务 Group` | `nps_question_group` 或等价 Group 表 | `售后服务` 的条件子 Group |
| S 列售后支持服务评分 | `nps_question_node` + `nps_answer_score` | 条件子域 0-10 NPS 评分 |
| T 列售后环节体验较好原因 | `nps_question_node` + `nps_answer_choice` | 多选推荐原因，按选项拆分 |
| U 列售后环节提升机会 | `nps_question_node` + `nps_answer_choice` | 多选提升机会，按选项拆分 |
| V 列售后环节主观反馈 | `nps_question_node` + `nps_answer_text` | 售后支持服务开放文本证据来源 |
| `品牌形象 Group` | `nps_question_group` 或等价 Group 表 | `综合` 的子业务领域，字段非连续 |
| BQ 列品牌形象评分 | `nps_question_node` + `nps_answer_score` | 子域 0-10 NPS 评分 |
| W 列品牌推荐原因 | `nps_question_node` + `nps_answer_choice` | 多选推荐原因，按选项拆分 |
| X 列品牌提升机会 | `nps_question_node` + `nps_answer_choice` | 多选提升机会，按选项拆分 |
| Y 列品牌主观反馈 | `nps_question_node` + `nps_answer_text` | 品牌形象开放文本证据来源 |
| `产品质量 Group` | `nps_question_group` 或等价 Group 表 | `综合` 的子诊断领域，由 `E` 中 `质量表现` 触发 |
| Z 列产品质量犹豫原因 | `nps_question_node` + `nps_answer_choice` + `nps_response_node_state` | 产品质量路由题，分流实际质量问题与质量担忧 |
| `实际质量问题 Group` | `nps_question_group` 或等价 Group 表 | `产品质量` 的条件子 Group |
| AA 列质量问题是否解决 | `nps_question_node` + `nps_answer_choice` | 质量问题解决状态，单选枚举 |
| AB 列遇到的质量问题 | `nps_question_node` + `nps_answer_text` | 已发生质量问题的文本证据来源 |
| `质量担忧 Group` | `nps_question_group` 或等价 Group 表 | `产品质量` 的条件子 Group |
| AC 列担心的质量问题 | `nps_question_node` + `nps_answer_text` | 未发生但担心的质量风险文本证据来源 |
| `产品体验 Group` | `nps_question_group` 或等价 Group 表 | `综合` 的子业务领域，父级字段非连续 |
| AD 列产品体验评分 | `nps_question_node` + `nps_answer_score` | 父级 0-10 NPS 评分 |
| BR 列产品体验推荐原因 | `nps_question_node` + `nps_answer_choice` | 父级多选推荐原因，按选项拆分 |
| BS 列产品体验提升机会 | `nps_question_node` + `nps_answer_choice` | 父级多选提升机会，按选项拆分 |
| AE-BB 产品属性字段 | `nps_question_group` + `nps_question_node` + 答案表 | 8 个产品属性 Group，每组评分、判断依据、不满意开放题 |
| AF/AI/AL/AO/AR/AU/AX/BA 判断依据选项 | `nps_question_group` + `nps_option_dictionary` + `nps_answer_choice` | 判断依据选项物化为第三级 Group，样本由多选答案 contains 关系决定 |

### 10.2 多选解析要求

`EnumArray` 字段当前按英文逗号 `,` 拆分。

但长期应满足：

- 原始字符串完整保存。
- 标准化选择项按选项字典拆分。
- 拆分规则记录在字段映射中，例如 `split_by: ","`。
- 后续若选项文本中存在逗号、空格差异、全角半角差异，应通过选项字典和清洗规则治理。

## 11. 对分析链路的影响

### 11.1 综合 NPS 是顶层分析入口

`综合 Group.NPS` 应作为整体 Relationship NPS 的核心指标，用于：

- Promoter / Passive / Detractor 分组。
- 月度 NPS 与置信区间。
- 与各子 Group、问题、选项、文本主题的驱动关系分析。
- 作为用户整体体验评价的主轴。

### 11.2 推荐原因应同时支持文本与枚举

推荐原因存在两种形态：

- 文本原因：更适合 LLM 语义聚类、证据引用、情绪/严重度/需求提取。
- 枚举原因：更适合结构化统计、提及率、分群差异和与 NPS 分组交叉。

两者是同一业务语义下的不同表达，不应互相覆盖。

字段类型决定后续分析方式：

| 字段类型 | 示例列 | 主要分析方式 | 典型产物 |
|---|---|---|---|
| `TEXT` / 主观题 | C | 文本清洗、有效性判断、LLM 聚类、情绪/严重度/对象/需求抽取、代表原文证据 | 主题、子主题、证据片段、行动线索、语义置信度 |
| `ENUM_ARRAY` / 选择题 | D | 选项拆分、选项字典治理、提及率、共现、分群交叉、Promoter/Passive/Detractor 差异 | 选项分布、提及率、交叉表、结构化候选问题 |

因此 `C/D` 后续不应进入同一个分析函数，也不应在 UI 上仅作为“原因”合并展示。更合理的方式是：

- 在业务对象层，它们共同属于 `Group.RecommendationReasons`。
- 在数据事实层，它们分别落到文本答案表和选择答案表。
- 在分析层，它们分别进入文本语义 Pipeline 和选择题统计 Pipeline。
- 在证据合成层，再把两类结果重新合并为同一个推荐原因证据集合。

### 11.3 提升机会是行动导向字段

`ImprovementOpportunities` 与推荐原因不同，它天然面向行动优先级：

- 用户认为哪些领域改善后会增加推荐意愿。
- 可作为 issue candidate 的候选来源。
- 可与后续子 Group 的低分、开放文本主题、驱动模型结果交叉验证。

## 12. 已确认约束与后续验证

### 12.1 已确认约束

1. `问卷下发ID` 全局唯一。它应作为跨月份、跨 sheet、跨问卷版本识别样本的原始自然主键。
2. 三组样本属性已确认：提交时间属性、作答采集属性、样本画像与组织属性。它们属于 `Response.Attributes`，不是业务 `Group`。
3. `BE` 提交月份是月份主轴；`BD/BI` 可用于问卷版本、触发批次和提交延迟分析。
4. `BG` IP 地址与 `BT` 客户靓号属于敏感/高基数字段，默认不进入驱动模型和 LLM prompt，导出需脱敏或权限控制。
5. `C` 文本原因与 `D` 枚举原因是同一业务问题的两种采集形态，不是两个业务问题。两者在业务对象层共同归入 `Group.RecommendationReasons`，在分析层按字段类型分流。
6. `D/E` 以及后续各子 Group 的枚举选项字典需要从历史月份中自动归集，并治理同义项、近义项、表述变化和历史遗留选项。
7. 各子 Group 下有独立选项字典。综合、销售服务、交付服务等 Group 的推荐原因和提升机会不共享同一组选项字典，但可以在更高层建立跨 Group 的标准化 taxonomy 映射。
8. `销售服务` 目前不拆分为更细子 Group，进店前沟通、人员服务体验、试乘试驾、价格管理、车主权益等先作为 `G/H` 选项存在。后续需要打开 Excel 对列结构、选项分布和是否存在隐藏层级做进一步验证。
9. `交付服务` 目前不拆分为更细子 Group，手续办理、等待期关怀、交车讲解、新车状态、到店交车流程效率、交车仪式等先作为 `K/L` 选项存在。
10. `售后服务` 已确认不是简单四列队形，而是带路由题的父 Group：`N` 判断是否进店维保，`O-R` 是 `维保服务` 条件子 Group，`S-V` 是 `售后支持服务` 条件子 Group。
11. 字段建模以 `90天NPS源数据` 为规范源表。`4月总体` 不用于字段位置定义，只用于验证月度数据集是否为规范源表样本子集。
12. `品牌形象` 已确认是 `综合` 的子 Group，且是非连续字段组：`BQ` 是品牌形象评分，`W/X/Y` 分别是推荐原因、提升机会和主观反馈。
13. `产品质量` 已确认是 `综合` 的子诊断 Group，由综合提升机会中的 `质量表现` 触发；`Z` 是质量追问路由题，`AA/AB` 属于实际质量问题分支，`AC` 属于质量担忧分支。
14. `产品体验` 已确认是 `综合` 的子 Group，包含父级字段 `AD + BR/BS`，并下挂 8 个产品属性 Group：整体造型设计、续航补能、空间舒适体验、驾驶体验、内外饰品质、智能空间、辅助驾驶、健康安全。
15. `产品体验` 已确认存在第三级 Group：`AF/AI/AL/AO/AR/AU/AX/BA` 的判断依据选项需要物化为各产品属性下的子 Group，例如 `产品体验 > 续航补能 > 续航`、`产品体验 > 智能空间 > 手机APP远控`。

### 12.2 仍需 Excel 验证的事项

- 除已核验的综合、销售服务、交付服务、售后服务、品牌形象、产品质量、产品体验外，其他子 Group 是否也按四列队形、条件队形、非连续字段组、诊断分支或三级属性组出现。
- 同一 Group 下推荐原因与提升机会的选项字典是否完全独立，是否存在复用、重命名或跨月变化。
- 主观反馈列中“其他请备注”等占位文本的实际形态，以及真实反馈是否可能与占位文本混写。
- 历史月份中是否出现新增、删除、合并、拆分或同义改写的选项。
- 售后服务中的 `S-V` 对 `N=是` 样本的触达规则存在问卷版本变化，后续导入时需要把提交时间/提交月份映射到明确问卷版本。
- 产品质量中的 `Z/AA/AB/AC` 触达规则存在问卷版本变化，当前由数据反推，后续需要用问卷平台配置进一步确认。

### 12.3 Excel 核验记录

核验文件：`/Users/yr/ai/nps/NPS—VOC -4月 - PNPS.xlsx`

已核验 sheet：

| Sheet | 行数 | 列数 | 结构观察 |
|---|---:|---:|---|
| `90天NPS源数据` | 8602 | 72 | 规范源表；用于字段建模 |
| `4月总体` | 325 | 71 | 仅用于验证月度数据集成员关系，不作为字段建模依据 |

已核验属性列：

| 属性组 | Excel 列 | 实际表头 | 当前归属 |
|---|---|---|---|
| 提交时间属性 | BD | 提交时间 | `Response.Attributes.submitted_at` |
| 提交时间属性 | BE | 提交月份 | `Response.Attributes.submitted_month` |
| 提交时间属性 | BI | 触发时间 | `Response.Attributes.triggered_at` |
| 作答采集属性 | BF | 答题时长 | `Response.Attributes.answer_duration_seconds` |
| 作答采集属性 | BG | IP地址 | `Response.Attributes.ip_address` |
| 作答采集属性 | BH | 平台类型 | `Response.Attributes.platform_type` |
| 样本画像与组织属性 | BJ | 大区 | `Response.Attributes.region` |
| 样本画像与组织属性 | BK | 城市 | `Response.Attributes.city` |
| 样本画像与组织属性 | BL | 门店 | `Response.Attributes.store` |
| 样本画像与组织属性 | BM | 车型 | `Response.Attributes.vehicle_model` |
| 样本画像与组织属性 | BN | 性别 | `Response.Attributes.gender` |
| 样本画像与组织属性 | BO | 年龄 | `Response.Attributes.age` |
| 样本画像与组织属性 | BT | 客户靓号 | `Response.Attributes.customer_number` |

属性列非空核验：

| 字段 | 非空数 | distinct |
|---|---:|---:|
| BD 提交时间 | 8601 | 8590 |
| BE 提交月份 | 8601 | 9 |
| BI 触发时间 | 8601 | 4799 |
| BF 答题时长 | 8601 | 1830 |
| BG IP地址 | 8601 | 8203 |
| BH 平台类型 | 7697 | 5 |
| BJ 大区 | 8601 | 8 |
| BK 城市 | 8601 | 192 |
| BL 门店 | 8601 | 281 |
| BM 车型 | 8601 | 6 |
| BN 性别 | 5908 | 2 |
| BO 年龄 | 5908 | 62 |
| BT 客户靓号 | 8601 | 8009 |

已核验列：

| Excel 列 | 实际表头 | 当前归属 |
|---|---|---|
| A | 问卷下发ID | `Response.survey_dispatch_id` |
| B | 综合您的整体体验，您有多大可能推荐阿维塔？ | `综合.NPS` |
| C | 请填写您给出该分数的原因： | `综合.RecommendationReasons[0]`，主观题 |
| D | 您觉得阿维塔的哪些方面值得推荐？ | `综合.RecommendationReasons[1]`，选择题 |
| E | 您认为阿维塔哪些方面提升后会增加您的推荐意愿？ | `综合.ImprovementOpportunities` |
| F/I | 销售服务相关四列 | `销售服务` Group |
| J/M | 交付服务相关四列 | `交付服务` Group |
| N | 请问您是否有进店做过维保服务？ | `售后服务.RoutingQuestions[0]` |
| O/R | 维保服务相关四列 | `售后服务 > 维保服务` 条件子 Group |
| S/V | 售后支持服务相关四列 | `售后服务 > 售后支持服务` 条件子 Group |
| W/X/Y | 品牌形象推荐原因、提升机会、主观反馈 | `品牌形象` Group 的非连续字段 |
| BQ | 品牌形象 | `品牌形象.NPS` |
| Z/AA/AB/AC | 产品质量犹豫原因、解决状态、实际问题文本、担忧问题文本 | `产品质量` 诊断 Group 及其条件分支 |
| AD | 产品体验 | `产品体验.NPS` |
| AE-BB | 产品属性评分、判断依据、不满意开放题 | `产品体验` 下的 8 个产品属性 Group；判断依据选项形成第三级 Group |
| BR/BS | 产品体验推荐原因、提升机会 | `产品体验` Group 的非连续父级字段 |

核验结论：

- 当前字段建模以 `90天NPS源数据` 为准；`4月总体` 已验证为源表样本子集，但不参与字段位置定义。
- `C/D` 并非完全相同的原始题干，但符合“同一业务问题的两种采集形态”：`C` 是开放文本推荐原因，`D` 是枚举推荐原因。
- `销售服务` 和 `交付服务` 在规范源表中呈现四列队形：`NPS`、`RecommendationReasons`、`ImprovementOpportunities`、`SubjectiveFeedbacks`。
- `售后服务` 在规范源表中呈现路由队形：`N` 为路由题，`O-R` 为维保服务分支，`S-V` 为售后支持服务分支。
- `品牌形象` 在规范源表中不是连续列组：`W/X/Y` 与 `BQ` 共同构成同一 Group；`BP` 是 `SourceID`，不是品牌形象评分。
- `产品质量` 在规范源表中呈现诊断分支：`Z` 是质量追问路由题；`Z=个人车辆遇到质量问题` 时触达 `AA/AB`，`Z=没遇到过质量问题，但担心产品质量` 时触达 `AC`。
- `产品体验` 在规范源表中是三级结构：`AD` 是父级评分，`BR/BS` 是父级推荐原因和提升机会，`AE-BB` 是 8 个产品属性 Group，每个属性 Group 的判断依据多选项进一步形成第三级 Group。
- `问卷下发ID` 在 `90天NPS源数据` 内部 8601 条非空记录全部唯一，在 `4月总体` 内部 324 条非空记录全部唯一。
- `4月总体` 的 324 个 `问卷下发ID` 全部存在于 `90天NPS源数据` 中，说明月度 sheet 可以建模为源数据样本的 dataset membership，而不是重复样本。
- Excel 表头中的 `售后服务` 与 `售后服务_1` 不应按列名直接建成两个并列顶层 Group；它们应恢复为 `售后服务` 父 Group 下的 `维保服务` 与 `售后支持服务` 两个条件子 Group。
