# P0 重设计真实数据验收记录

日期：2026-05-16  
分支：`redesign/nps-system-ui-v2`  
数据文件：`npx.xlsx`，第一个 sheet：`90天NPS源数据`

## 1. 验收结论

P0 重设计已通过一轮真实数据端到端验证：系统能够以 `提交月份` 作为月份主轴，完整导入 8601 份样本和 72 个问卷字段，逆向形成问卷节点、跳转路径、层级分析对象，并在前端提供月度驾驶舱、板块工作台、问卷上下文和原始答案长表。

本次验收确认 Harness 不再作为独立主页面出现，而是保留为后续模型/LLM 节点的透明解释组件。当前 P0 前端入口聚焦业务分析主线：月份 -> 同级板块 -> 板块下钻 -> 问卷上下文/原始数据验证。

## 2. 后端验证

执行命令：

```bash
PYTHONPATH=src $HOME/.base-env/bin/pytest -q
```

结果：

- 99 个测试通过。
- 4 个 SQLAlchemy `datetime.utcnow()` 弃用警告，未影响功能。

迁移命令：

```bash
$HOME/.base-env/bin/alembic upgrade head
```

结果：

- Alembic 使用 PostgreSQL backend，迁移到 head 成功。
- 本地 shell 没有全局 `alembic` 命令，因此按项目约定使用 `$HOME/.base-env/bin/alembic`。

真实数据初始化命令：

```bash
PYTHONPATH=src $HOME/.base-env/bin/nps init-data --path npx.xlsx --sheet-index 0 --reset
```

初始化结果：

- `row_count`: 8601
- `column_count`: 72
- `question_node_count`: 72
- `edge_count`: 5
- `month_column`: `提交月份`
- `detected_months`: `2025-09` 至 `2026-05`，共 9 个业务月份
- `llm_subjective_text_count`: 2979
- `metric_result_count`: 7
- `evidence_item_count`: 4
- `issue_card_count`: 1
- LLM 资源读取到 `deepseek` provider、`deepseek-v4-flash` model、`max_concurrency=2`；API key 仅从环境读取，不入库。

## 3. API 验证

后端服务：`http://127.0.0.1:8000`

已验证接口：

- `GET /api/months`
  - 返回 9 个业务月份。
  - `2025-09` 样本 1020，`2026-05` 样本 43。
  - 每个月关联同一套问卷版本，`question_count=72`。

- `GET /api/months/2025-09/dashboard`
  - `overall.metric.n=1020`
  - `overall.metric.nps_like=0.5970588235294118`
  - `board_metrics_count=4`
  - 板块指标包含：销售服务、交付服务、售后服务、产品体验评分。

- `GET /api/months/2025-09/analysis-objects`
  - 返回 72 个分析对象。
  - 层级分布：`overall=1`、`board=5`、`sub_domain=8`、`text_question=14`、`question=44`。

- `GET /api/months/2025-09/survey-context`
  - 返回 7 个原始问卷 section。
  - 图谱包含 72 个节点、5 条边。
  - 可定位续航补能路径：`产品体验评分 -> 产品体验改进方向 -> 续航补能评分 -> 续航补能不满意原因`。

- `GET /api/months/2025-09/raw-answers?limit=25&offset=0`
  - `total=1020`
  - 当前页转换为 3352 条答案长表记录。
  - 每条记录包含 `source_id`、`response_id`、`period_key`、`business_domain`、`survey_path`、`question_text`、`answer_kind`、`node_state` 等验证字段。

## 4. 前端验证

前端构建命令：

```bash
cd frontend
npm run build
```

结果：

- `tsc && vite build` 通过。
- Vite 提示主 chunk 大于 500 kB，这是 ECharts、AG Grid、React Flow 引入后的体积提示，不是编译错误。

浏览器验证地址：

- `http://127.0.0.1:5175/`
- 说明：5173/5174 已被本机其他服务占用，本次 Vite dev server 自动使用 5175。

已验证页面能力：

- 月度驾驶舱
  - 月份选择来自 `提交月份`：`2025-09` 至 `2026-05`。
  - 整体 NPS 化指标显示 `60`，样本数 `1020`。
  - 同级板块表格展示销售服务、交付服务、售后服务、产品体验评分、品牌形象；缺失指标保持为空值，不伪装为 0。

- 板块工作台
  - 从产品体验评分进入工作台后，仅展示直属下级对象。
  - 子对象包含续航补能、辅助驾驶、空间、内饰等产品体验下级项。
  - 页面不把二级板块和三级子域混在同一个比较表中。

- 问卷上下文
  - Drawer 可打开原始呈现、跳转路径、变迁历史。
  - 路径图渲染 72 个节点、5 条边。
  - 图中可见续航补能评分、续航补能判断依据、续航补能不满意原因。

- 原始数据浏览
  - 展示同一月份答案长表。
  - 当前页样本数 25，答案行 3352。
  - 样本 ID 在 UI 中短显示，完整 `source_id` / `response_id` 仍保留在 tooltip 和 CSV 导出中。
  - CSV 导出增加 UTF-8 BOM，并对 `= + - @` 等公式注入前缀做保护。

前端质量检查：

- 未发现中文乱码。
- 桌面宽度下未出现页面级水平溢出。
- 交互过程中未捕获前端运行时错误或 warning。
- 关键 API fetch 均返回并完成渲染。

## 5. 已知后续项

- 前端主 chunk 偏大，后续可对 ECharts、AG Grid、React Flow、路由页面做动态拆包。
- Dashboard 趋势目前依赖当前已导入数据和指标定义，后续跨月指标体系成熟后应补充趋势序列和可比较口径说明。
- Harness 组件当前作为模型/LLM 节点透明解释组件保留，后续应在具体驱动模型、主观题聚类、结果评测节点接入，而不是作为独立页面。
- 问卷变迁历史目前因 `npx.xlsx` 只有一套问卷版本，返回为空；未来多月份多版本导入后应继续验证跨版本链接。
