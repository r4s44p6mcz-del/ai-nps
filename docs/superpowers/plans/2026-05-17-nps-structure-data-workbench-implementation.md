# NPS Structure Data Workbench Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the P0 structure-aware NPS workbench: generic questionnaire links, no-dead-end board analysis, database object browser, and safe SQL Copilot preview.

**Architecture:** Backend keeps the database as factual storage and exposes curated objects through Python services. Questionnaire inference produces parent links, path edges, and auxiliary related-object links without pretending every inferred relation is a true jump. Frontend replaces the small board AG Grid with level-aware visual objects, keeps AG Grid for large raw tables, and adds a database object + SQL Copilot workbench.

**Tech Stack:** Python 3.12, FastAPI, SQLAlchemy, Pydantic, PostgreSQL, pytest, React 18, TypeScript, TanStack Query, ECharts, AG Grid for large tabular data, Vite.

---

## File Structure

- Modify: `src/nps_platform/inference/analysis_hierarchy.py`  
  Owns question-level metadata: analysis level, parent display name, business domain, comparable group, survey path.
- Modify: `src/nps_platform/inference/survey_builder.py`  
  Owns inferred parent edges and branch/related links generated from each imported sheet.
- Modify: `src/nps_platform/importers/excel_importer.py`  
  Persists inferred parent relationships, `question_edge`, and `survey_question_link` rows.
- Create: `src/nps_platform/services/structure_gaps.py`  
  Computes orphan, low-confidence, no-edge-path, no-sample, and template-only structure issues.
- Create: `src/nps_platform/services/data_objects.py`  
  Exposes curated database objects with mission, logic, field dictionary, warnings, and paginated rows.
- Create: `src/nps_platform/services/sql_copilot.py`  
  Generates deterministic SQL previews for P0, validates read-only SQL, and prepares the context contract for LLM-backed generation.
- Modify: `src/nps_platform/schemas/workbench.py`  
  Adds Pydantic response/request models for related analysis objects, data objects, structure gaps, and SQL Copilot.
- Modify: `src/nps_platform/api/routes_workbench.py`  
  Adds APIs for data objects, object rows, structure gaps, related analysis objects, and SQL Copilot preview.
- Modify: `src/nps_platform/services/analysis_objects.py`  
  Adds helper summaries needed by board matrix and related-object fallback.
- Create: `frontend/src/components/analysis/BoardObjectMatrix.tsx`  
  Visual board matrix replacing the small board AG Grid.
- Create: `frontend/src/components/analysis/EmbeddedMetricCell.tsx`  
  Compact NPS-like bar, sample status, and promoter/passive/detractor summary.
- Create: `frontend/src/components/analysis/CapabilityChips.tsx`  
  Renders score, choice, text, driver, LLM, Harness, and governance capability tags.
- Create: `frontend/src/components/analysis/ObjectContextBar.tsx`  
  Persistent board/sub-domain/question context bar.
- Create: `frontend/src/components/analysis/DrilldownOrRelatedPanel.tsx`  
  Shows direct children first, related objects second, and governance/data exits third.
- Create: `frontend/src/components/raw-data/DataObjectCatalog.tsx`  
  Left-side curated database object catalog.
- Create: `frontend/src/components/raw-data/DataObjectDetailPanel.tsx`  
  Right-side mission, logic, fields, warnings, and SQL Copilot explanation.
- Create: `frontend/src/components/raw-data/SqlCopilotPanel.tsx`  
  Prism-inspired chat-like SQL preview panel with scenario prompts.
- Modify: `frontend/src/components/MonthDashboardPage.tsx`  
  Replaces duplicated board chart + board AG Grid with one level-aware matrix.
- Modify: `frontend/src/components/BoardWorkbenchPage.tsx`  
  Adds stable context, same-level switch, direct/related fallback, and no-dead-end states.
- Modify: `frontend/src/components/RawDataBrowserPage.tsx`  
  Rebuilds raw data as database object workbench, keeping AG Grid for object rows.
- Modify: `frontend/src/types/workbench.ts` and `frontend/src/api.ts`  
  Adds client types and fetch functions for the new APIs.
- Modify: `frontend/src/App.tsx`  
  Loads data objects, related object fallback, and SQL Copilot responses for the current month.
- Modify: `frontend/src/styles.css`  
  Adds light-mode Prism-compatible layout, vertical-first spacing, matrix rows, data-object panels, and Copilot states.
- Test: `tests/test_analysis_hierarchy.py`  
  Adds multi-domain metadata tests.
- Test: `tests/test_survey_builder.py`  
  Adds generic link inference tests.
- Test: `tests/test_structure_gaps.py`  
  Adds structure issue tests.
- Test: `tests/test_data_objects.py`  
  Adds curated data object service tests.
- Test: `tests/test_sql_copilot.py`  
  Adds read-only SQL validation and prompt-preview tests.
- Test: `tests/test_workbench_api.py`  
  Adds API smoke coverage for new endpoints.

## Shared Verification Commands

- Backend focused tests:

```bash
uv run pytest tests/test_analysis_hierarchy.py tests/test_survey_builder.py tests/test_structure_gaps.py tests/test_data_objects.py tests/test_sql_copilot.py tests/test_workbench_api.py -q
```

- Full backend tests:

```bash
uv run pytest -q
```

- Frontend build:

```bash
cd frontend && npm run build
```

- API smoke checks against local backend:

```bash
curl -s http://127.0.0.1:8000/api/months | python -m json.tool | sed -n '1,80p'
curl -s http://127.0.0.1:8000/api/months/2025-09/data-objects | python -m json.tool | sed -n '1,140p'
curl -s "http://127.0.0.1:8000/api/months/2025-09/data-objects/quality_structure_gaps/rows?limit=20" | python -m json.tool | sed -n '1,180p'
```

---

### Task 1: Generic Questionnaire Structure Inference

**Files:**
- Modify: `src/nps_platform/inference/analysis_hierarchy.py`
- Modify: `src/nps_platform/inference/survey_builder.py`
- Modify: `src/nps_platform/importers/excel_importer.py`
- Test: `tests/test_analysis_hierarchy.py`
- Test: `tests/test_survey_builder.py`

- [ ] **Step 1: Add failing metadata tests for non-endurance domains**

Add these tests to `tests/test_analysis_hierarchy.py`:

```python
def test_sales_open_text_belongs_to_sales_domain():
    profile = infer_question_profile("购车环节中，您还有哪些感受或建议？", ["销售顾问讲解清楚"])

    metadata = infer_analysis_metadata(profile)

    assert metadata.analysis_level == "text_question"
    assert metadata.business_domain == "销售服务"
    assert metadata.parent_display_name == "销售服务"
    assert metadata.comparable_group == "销售服务:text"
    assert metadata.survey_path == ["总体体验评分", "销售服务", "购车环节主观反馈"]


def test_after_sales_open_text_belongs_to_after_sales_domain():
    profile = infer_question_profile("维保服务中，您还有哪些不满意或建议？", ["等待时间长"])

    metadata = infer_analysis_metadata(profile)

    assert metadata.analysis_level == "text_question"
    assert metadata.business_domain == "售后服务"
    assert metadata.parent_display_name == "售后服务"
    assert metadata.comparable_group == "售后服务:text"
    assert metadata.survey_path == ["总体体验评分", "售后服务", "维保服务主观反馈"]


def test_product_non_endurance_text_maps_to_product_sub_domain():
    profile = infer_question_profile("您对辅助驾驶还有哪些建议？", ["识别变道不够稳定"])

    metadata = infer_analysis_metadata(profile)

    assert metadata.analysis_level == "text_question"
    assert metadata.business_domain == "产品体验"
    assert metadata.parent_display_name == "辅助驾驶评分"
    assert metadata.comparable_group == "产品体验:text"
    assert metadata.survey_path == ["总体体验评分", "产品体验评分", "辅助驾驶评分", "辅助驾驶主观反馈"]
```

- [ ] **Step 2: Run metadata tests and verify failure**

Run:

```bash
uv run pytest tests/test_analysis_hierarchy.py -q
```

Expected: the three new tests fail because current open text metadata has no parent.

- [ ] **Step 3: Implement deterministic domain metadata rules**

Update `src/nps_platform/inference/analysis_hierarchy.py`:

```python
SERVICE_DOMAIN_RULES = [
    ("销售服务", ("销售", "购车", "门店", "顾问", "试驾")),
    ("交付服务", ("交付", "提车", "交车")),
    ("售后服务", ("售后", "维保", "维修", "保养", "服务中心")),
    ("品牌形象", ("品牌", "形象", "传播", "认知")),
]

PRODUCT_SUB_DOMAIN_RULES = {
    "续航补能评分": ("续航", "补能", "充电", "能耗"),
    "智能空间评分": ("智能空间", "座舱", "车机", "语音", "屏幕"),
    "辅助驾驶评分": ("辅助驾驶", "智驾", "泊车", "领航"),
    "驾驶体验评分": ("驾驶体验", "操控", "动力", "制动"),
    "空间舒适评分": ("空间舒适", "空间", "座椅", "舒适"),
    "健康安全评分": ("健康安全", "安全", "异味", "健康"),
    "内外饰评分": ("内外饰", "内饰", "外饰", "材质"),
    "造型设计评分": ("造型", "外观", "设计"),
}


def _service_domain_for(name: str, module: str) -> str | None:
    text = f"{module} {name}"
    for domain, keywords in SERVICE_DOMAIN_RULES:
        if any(keyword in text for keyword in keywords):
            return domain
    return None


def _product_sub_domain_for(name: str) -> str | None:
    for score_name, keywords in PRODUCT_SUB_DOMAIN_RULES.items():
        if any(keyword in name for keyword in keywords):
            return score_name
    return None
```

Then update `infer_analysis_metadata()` so:

- Service-domain text questions use the service board as `parent_display_name`.
- Product-domain text questions use the matched sub-domain score as `parent_display_name`.
- Other open text questions remain visible as `text_question` with `parent_display_name=None`.
- Product sub-domain score path stays `["总体体验评分", "产品体验评分", name]`.

- [ ] **Step 4: Run metadata tests and verify pass**

Run:

```bash
uv run pytest tests/test_analysis_hierarchy.py -q
```

Expected: all tests pass.

- [ ] **Step 5: Add failing survey builder tests for generic edges and related links**

Add to `tests/test_survey_builder.py`:

```python
def test_builds_service_domain_parent_links_without_endurance_template():
    sheet = SheetProfile(
        sheet_name="多业务域",
        row_count=3,
        column_count=5,
        sheet_sha256="service-domains",
        columns=[
            ColumnProfile(0, "综合您的整体体验，您有多大可能推荐阿维塔？", "number", [9, 8, 6]),
            ColumnProfile(1, "销售服务", "number", [10, 8, 6]),
            ColumnProfile(2, "购车环节中，您还有哪些感受或建议？", "string", ["讲解清楚"]),
            ColumnProfile(3, "售后服务", "number", [9, 7, 5]),
            ColumnProfile(4, "维保服务中，您还有哪些不满意或建议？", "string", ["等待时间长"]),
        ],
        rows=[],
    )

    structure = build_survey_structure(sheet, period_key="2026-04")
    by_name = {node.display_name: node for node in structure.nodes}

    assert by_name["购车环节主观反馈"].parent_display_name == "销售服务"
    assert by_name["维保服务主观反馈"].parent_display_name == "售后服务"
    assert ("销售服务", "购车环节主观反馈") in {
        (edge.source_display_name, edge.target_display_name) for edge in structure.edges
    }
    assert ("售后服务", "维保服务主观反馈") in {
        (edge.source_display_name, edge.target_display_name) for edge in structure.edges
    }


def test_builds_product_sub_domain_links_for_multiple_domains():
    sheet = SheetProfile(
        sheet_name="产品域",
        row_count=3,
        column_count=5,
        sheet_sha256="product-domains",
        columns=[
            ColumnProfile(0, "产品体验", "number", [9, 8, 6]),
            ColumnProfile(1, "辅助驾驶是否满意", "number", [10, 8, 6]),
            ColumnProfile(2, "您对辅助驾驶还有哪些建议？", "string", ["识别变道不稳"]),
            ColumnProfile(3, "空间舒适是否满意", "number", [9, 8, 5]),
            ColumnProfile(4, "您对空间舒适还有哪些建议？", "string", ["后排坐垫偏短"]),
        ],
        rows=[],
    )

    structure = build_survey_structure(sheet, period_key="2026-04")
    edge_pairs = {(edge.source_display_name, edge.target_display_name) for edge in structure.edges}

    assert ("产品体验评分", "辅助驾驶评分") in edge_pairs
    assert ("辅助驾驶评分", "辅助驾驶主观反馈") in edge_pairs
    assert ("产品体验评分", "空间舒适评分") in edge_pairs
    assert ("空间舒适评分", "空间舒适主观反馈") in edge_pairs
```

- [ ] **Step 6: Run survey builder tests and verify failure**

Run:

```bash
uv run pytest tests/test_survey_builder.py -q
```

Expected: new tests fail because only the endurance path currently creates edges.

- [ ] **Step 7: Implement generic edge generation**

In `src/nps_platform/inference/survey_builder.py`:

- Keep `endurance_path` and `missing_path_names` for backward-compatible tests.
- Add `_build_generic_edges(nodes)` returning `InferredEdge` rows:
  - Parent to child for every node with `parent_display_name`.
  - `edge_type="hierarchy_inferred"` and `condition={"rule": "metadata_parent"}`.
  - `confidence=0.82` for service text and product non-endurance inferred links.
  - Avoid duplicate `(source_display_name, target_display_name, edge_type)` rows.
- Add endurance branch conditions only when the pair exists, preserving `branch_condition` edges.
- Return `edges = branch_edges + hierarchy_edges_without_duplicate_pairs`.

Use this implementation shape:

```python
def _build_hierarchy_edges(nodes: list[QuestionProfile]) -> list[InferredEdge]:
    by_display_name = {node.display_name: node for node in nodes}
    edges: list[InferredEdge] = []
    seen: set[tuple[str, str, str]] = set()
    for node in nodes:
        parent = node.parent_display_name
        if not parent or parent not in by_display_name:
            continue
        key = (parent, node.display_name, "hierarchy_inferred")
        if key in seen:
            continue
        seen.add(key)
        edges.append(
            InferredEdge(
                source_display_name=parent,
                target_display_name=node.display_name,
                edge_type="hierarchy_inferred",
                condition={"rule": "metadata_parent"},
                confidence=min(node.confidence, 0.82),
            )
        )
    return edges
```

- [ ] **Step 8: Persist inferred parent and link rows**

In `src/nps_platform/importers/excel_importer.py`, find where `QuestionNode` and `QuestionEdge` rows are created. Ensure:

- `QuestionNode.parent_question_id` is set by resolving `node.parent_display_name` within the same survey version.
- `hierarchy_inferred` edges are saved to `core.question_edge`.
- For lower-confidence hierarchy edges, also save `SurveyQuestionLink` with `link_type="related_inferred"` and `evidence_json={"source": "survey_builder", "edge_type": edge.edge_type}`.

The persistence rule should never create cross-version links.

- [ ] **Step 9: Run structure inference tests**

Run:

```bash
uv run pytest tests/test_analysis_hierarchy.py tests/test_survey_builder.py tests/test_excel_importer.py tests/test_initialization.py -q
```

Expected: pass.

- [ ] **Step 10: Commit**

```bash
git add src/nps_platform/inference/analysis_hierarchy.py src/nps_platform/inference/survey_builder.py src/nps_platform/importers/excel_importer.py tests/test_analysis_hierarchy.py tests/test_survey_builder.py
git commit -m "feat: infer generic survey structure"
```

---

### Task 2: Structure Gap and Related Object Services

**Files:**
- Create: `src/nps_platform/services/structure_gaps.py`
- Modify: `src/nps_platform/services/analysis_objects.py`
- Modify: `src/nps_platform/schemas/workbench.py`
- Modify: `src/nps_platform/api/routes_workbench.py`
- Test: `tests/test_structure_gaps.py`
- Test: `tests/test_workbench_api.py`

- [ ] **Step 1: Add schemas**

Append to `src/nps_platform/schemas/workbench.py`:

```python
class StructureGap(BaseModel):
    gap_key: str
    period_key: str
    question_id: str | None = None
    display_name: str
    analysis_level: str | None = None
    business_domain: str | None = None
    gap_type: str
    severity: str
    summary: str
    suggested_action: str
    evidence: dict[str, Any]


class RelatedAnalysisObjectsResponse(BaseModel):
    period_key: str
    selected_object_id: str
    direct_children: list[AnalysisObjectSummary]
    related_objects: list[AnalysisObjectSummary]
    structure_gaps: list[StructureGap]
```

- [ ] **Step 2: Add failing structure gap tests**

Create `tests/test_structure_gaps.py`:

```python
from nps_platform.config import Settings
from nps_platform.services.structure_gaps import StructureGapService


def test_structure_gaps_expose_orphan_text_and_template_history():
    service = StructureGapService(Settings().database_url)

    gaps = service.list_gaps("2025-09")
    gap_types = {gap.gap_type for gap in gaps}

    assert "endurance_template_only" in gap_types or "orphan_text_question" in gap_types
    assert all(gap.period_key == "2025-09" for gap in gaps)
    assert all(gap.summary for gap in gaps)
    assert all(gap.suggested_action for gap in gaps)


def test_related_objects_for_service_board_have_fallback_items():
    service = StructureGapService(Settings().database_url)
    selected = service.find_object_by_display_name("2025-09", "销售服务")

    result = service.related_objects("2025-09", selected.object_id)

    assert result.selected_object_id == selected.object_id
    assert result.direct_children or result.related_objects
    assert any(item.business_domain == "销售服务" for item in result.direct_children + result.related_objects)
```

- [ ] **Step 3: Run tests and verify failure**

Run:

```bash
uv run pytest tests/test_structure_gaps.py -q
```

Expected: import failure because service does not exist.

- [ ] **Step 4: Implement `StructureGapService`**

Create `src/nps_platform/services/structure_gaps.py` with:

- `list_gaps(period_key: str) -> list[StructureGap]`
- `find_object_by_display_name(period_key: str, display_name: str) -> AnalysisObjectSummary`
- `related_objects(period_key: str, object_id: str) -> RelatedAnalysisObjectsResponse`

Implementation rules:

- Resolve survey versions from `Response.attributes_json ->> RESPONSE_MONTH_COLUMN`.
- Use `AnalysisObjectService.list_objects(period_key)` for summaries.
- Direct children are objects with `parent_object_id == object_id`.
- Related objects are same `business_domain` and not the selected object or direct child.
- Gap types:
  - `orphan_text_question`: text question with no parent and `answered_count > 0`.
  - `orphan_question`: non-board, non-overall question with no parent and `answered_count > 0`.
  - `zero_sample_board`: board object with `answered_count == 0`.
  - `endurance_template_only`: when `question_edge` count is non-zero and every edge target/source display name is in the historical endurance set.
  - `low_confidence_mapping`: node confidence below `0.8`.
- Severity:
  - `high` for orphan text with answers and template-only edges.
  - `medium` for orphan questions.
  - `info` for zero sample board.

- [ ] **Step 5: Add related object API**

In `src/nps_platform/api/routes_workbench.py`:

```python
def structure_gap_service() -> StructureGapService:
    return StructureGapService(Settings().database_url)


@router.get("/months/{period_key}/structure-gaps", response_model=list[StructureGap])
def list_structure_gaps(period_key: str) -> list[StructureGap]:
    return structure_gap_service().list_gaps(period_key)


@router.get(
    "/months/{period_key}/analysis-objects/{object_id}/related",
    response_model=RelatedAnalysisObjectsResponse,
)
def get_related_analysis_objects(period_key: str, object_id: str) -> RelatedAnalysisObjectsResponse:
    try:
        return structure_gap_service().related_objects(period_key, object_id)
    except ValueError as exc:
        raise not_found(exc) from exc
```

Import `StructureGap`, `RelatedAnalysisObjectsResponse`, and `StructureGapService`.

- [ ] **Step 6: Add API tests**

Append to `tests/test_workbench_api.py`:

```python
def test_structure_gap_api_returns_actionable_items():
    client = TestClient(create_app())

    response = client.get("/api/months/2025-09/structure-gaps")

    assert response.status_code == 200
    rows = response.json()
    assert isinstance(rows, list)
    assert all("gap_type" in row and "suggested_action" in row for row in rows)


def test_related_objects_api_prevents_service_board_dead_end():
    client = TestClient(create_app())
    objects = client.get("/api/months/2025-09/analysis-objects").json()
    sales = next(item for item in objects if item["display_name"] == "销售服务")

    response = client.get(f"/api/months/2025-09/analysis-objects/{sales['object_id']}/related")

    assert response.status_code == 200
    payload = response.json()
    assert payload["direct_children"] or payload["related_objects"]
```

- [ ] **Step 7: Run tests**

```bash
uv run pytest tests/test_structure_gaps.py tests/test_workbench_api.py -q
```

Expected: pass.

- [ ] **Step 8: Commit**

```bash
git add src/nps_platform/services/structure_gaps.py src/nps_platform/services/analysis_objects.py src/nps_platform/schemas/workbench.py src/nps_platform/api/routes_workbench.py tests/test_structure_gaps.py tests/test_workbench_api.py
git commit -m "feat: expose structure gaps and related objects"
```

---

### Task 3: Curated Data Object API

**Files:**
- Create: `src/nps_platform/services/data_objects.py`
- Modify: `src/nps_platform/schemas/workbench.py`
- Modify: `src/nps_platform/api/routes_workbench.py`
- Test: `tests/test_data_objects.py`
- Test: `tests/test_workbench_api.py`

- [ ] **Step 1: Add schemas**

Append to `src/nps_platform/schemas/workbench.py`:

```python
class DataObjectField(BaseModel):
    name: str
    type: str
    description: str
    source: str
    nullable: bool = True


class DataObjectSummary(BaseModel):
    key: str
    title: str
    schema_group: str
    mission: str
    grain: str
    default_sort: list[str]


class DataObjectDetail(DataObjectSummary):
    logic: str
    source_tables: list[str]
    fields: list[DataObjectField]
    warnings: list[str]
    sample_prompts: list[str]


class DataObjectRowsPage(BaseModel):
    period_key: str
    object_key: str
    total: int
    limit: int
    offset: int
    rows: list[dict[str, Any]]
```

- [ ] **Step 2: Add failing service tests**

Create `tests/test_data_objects.py`:

```python
from nps_platform.config import Settings
from nps_platform.services.data_objects import DataObjectService


def test_data_object_catalog_has_required_p0_objects():
    service = DataObjectService(Settings().database_url)

    objects = service.list_objects("2025-09")
    keys = {item.key for item in objects}

    assert {
        "fact_answer_long",
        "catalog_question_nodes",
        "catalog_question_edges",
        "quality_structure_gaps",
        "llm_task_trace",
    }.issubset(keys)


def test_question_node_object_explains_fields_and_returns_rows():
    service = DataObjectService(Settings().database_url)

    detail = service.get_object("2025-09", "catalog_question_nodes")
    page = service.list_rows("2025-09", "catalog_question_nodes", limit=10, offset=0)

    assert detail.mission
    assert any(field.name == "display_name" for field in detail.fields)
    assert page.period_key == "2025-09"
    assert page.object_key == "catalog_question_nodes"
    assert page.rows


def test_quality_structure_gaps_rows_use_gap_schema():
    service = DataObjectService(Settings().database_url)

    page = service.list_rows("2025-09", "quality_structure_gaps", limit=20, offset=0)

    assert all("gap_type" in row for row in page.rows)
    assert all("suggested_action" in row for row in page.rows)
```

- [ ] **Step 3: Run data object tests and verify failure**

```bash
uv run pytest tests/test_data_objects.py -q
```

Expected: import failure because service does not exist.

- [ ] **Step 4: Implement data object service**

Create `src/nps_platform/services/data_objects.py`.

Define object metadata in a module-level dict with exactly these keys:

- `fact_answer_long`
- `catalog_question_nodes`
- `catalog_question_edges`
- `quality_structure_gaps`
- `llm_task_trace`

Implementation:

- `list_objects(period_key)` returns summaries for all five objects.
- `get_object(period_key, object_key)` returns detail and raises `ValueError` for unknown keys.
- `list_rows(period_key, object_key, limit, offset)` caps `limit` to `500`.
- `fact_answer_long` delegates to `RawAnswerService.list_answers()` and converts rows with `model_dump()`.
- `quality_structure_gaps` delegates to `StructureGapService.list_gaps()`.
- `catalog_question_nodes` queries `QuestionNode` within period survey versions and returns:
  `question_id`, `display_name`, `source_column`, `module`, `question_type`, `analysis_level`, `parent_question_id`, `business_domain`, `comparable_group`, `survey_path`, `ordinal`, `confidence`.
- `catalog_question_edges` joins `QuestionEdge` to source/target nodes and returns:
  `edge_id`, `source_question_id`, `source_display_name`, `target_question_id`, `target_display_name`, `edge_type`, `condition`, `confidence`.
- `llm_task_trace` returns `LlmTask` rows whose `input_scope_json.period_key` equals `period_key`, with model/provider fields when resolvable.

- [ ] **Step 5: Add data object API**

In `src/nps_platform/api/routes_workbench.py`:

```python
def data_object_service() -> DataObjectService:
    return DataObjectService(Settings().database_url)


@router.get("/months/{period_key}/data-objects", response_model=list[DataObjectSummary])
def list_data_objects(period_key: str) -> list[DataObjectSummary]:
    return data_object_service().list_objects(period_key)


@router.get("/months/{period_key}/data-objects/{object_key}", response_model=DataObjectDetail)
def get_data_object(period_key: str, object_key: str) -> DataObjectDetail:
    try:
        return data_object_service().get_object(period_key, object_key)
    except ValueError as exc:
        raise not_found(exc) from exc


@router.get(
    "/months/{period_key}/data-objects/{object_key}/rows",
    response_model=DataObjectRowsPage,
)
def list_data_object_rows(
    period_key: str,
    object_key: str,
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
) -> DataObjectRowsPage:
    try:
        return data_object_service().list_rows(period_key, object_key, limit=limit, offset=offset)
    except ValueError as exc:
        raise not_found(exc) from exc
```

Import the new schemas and service.

- [ ] **Step 6: Add API smoke tests**

Append to `tests/test_workbench_api.py`:

```python
def test_data_object_catalog_and_rows_api():
    client = TestClient(create_app())

    catalog = client.get("/api/months/2025-09/data-objects")
    assert catalog.status_code == 200
    keys = {item["key"] for item in catalog.json()}
    assert "quality_structure_gaps" in keys

    detail = client.get("/api/months/2025-09/data-objects/catalog_question_nodes")
    assert detail.status_code == 200
    assert detail.json()["fields"]

    rows = client.get("/api/months/2025-09/data-objects/catalog_question_nodes/rows?limit=5")
    assert rows.status_code == 200
    assert rows.json()["rows"]
```

- [ ] **Step 7: Run tests**

```bash
uv run pytest tests/test_data_objects.py tests/test_workbench_api.py -q
```

Expected: pass.

- [ ] **Step 8: Commit**

```bash
git add src/nps_platform/services/data_objects.py src/nps_platform/schemas/workbench.py src/nps_platform/api/routes_workbench.py tests/test_data_objects.py tests/test_workbench_api.py
git commit -m "feat: add curated data object api"
```

---

### Task 4: SQL Copilot Preview and Safety

**Files:**
- Create: `src/nps_platform/services/sql_copilot.py`
- Modify: `src/nps_platform/schemas/workbench.py`
- Modify: `src/nps_platform/api/routes_workbench.py`
- Test: `tests/test_sql_copilot.py`
- Test: `tests/test_workbench_api.py`

- [ ] **Step 1: Add schemas**

Append to `src/nps_platform/schemas/workbench.py`:

```python
class SqlCopilotRequest(BaseModel):
    object_key: str
    user_prompt: str
    scenario_key: str | None = None


class SqlSafetyCheck(BaseModel):
    allowed: bool
    reasons: list[str]
    normalized_sql: str


class SqlCopilotResponse(BaseModel):
    period_key: str
    object_key: str
    scenario_key: str | None
    generated_sql: str
    explanation: str
    used_objects: list[str]
    filters: list[str]
    warnings: list[str]
    safety: SqlSafetyCheck
```

- [ ] **Step 2: Add failing tests**

Create `tests/test_sql_copilot.py`:

```python
from nps_platform.config import Settings
from nps_platform.services.sql_copilot import SqlCopilotService, validate_readonly_sql


def test_validate_readonly_sql_rejects_mutation():
    result = validate_readonly_sql("drop table core.response")

    assert result.allowed is False
    assert any("DROP" in reason for reason in result.reasons)


def test_validate_readonly_sql_adds_limit_for_select():
    result = validate_readonly_sql("select * from fact_answer_long")

    assert result.allowed is True
    assert result.normalized_sql.lower().endswith("limit 200")


def test_copilot_generates_structure_gap_query_with_month_filter():
    service = SqlCopilotService(Settings().database_url)

    response = service.preview(
        period_key="2025-09",
        object_key="quality_structure_gaps",
        user_prompt="找出当前月份问卷结构缺口",
        scenario_key="structure_gaps",
    )

    assert response.safety.allowed is True
    assert "quality_structure_gaps" in response.generated_sql
    assert "2025-09" in response.generated_sql
    assert response.used_objects == ["quality_structure_gaps"]
```

- [ ] **Step 3: Run tests and verify failure**

```bash
uv run pytest tests/test_sql_copilot.py -q
```

Expected: import failure because service does not exist.

- [ ] **Step 4: Implement deterministic SQL Copilot V0**

Create `src/nps_platform/services/sql_copilot.py`.

Rules:

- `validate_readonly_sql(sql: str) -> SqlSafetyCheck`
  - Strip trailing semicolons.
  - Reject mutation keywords using case-insensitive word matching:
    `INSERT`, `UPDATE`, `DELETE`, `TRUNCATE`, `DROP`, `ALTER`, `CREATE`, `COPY`, `CALL`, `DO`.
  - Allow only statements beginning with `SELECT`, `WITH`, or `EXPLAIN`.
  - Add `LIMIT 200` when no limit exists.
  - Clamp limits above `5000` to `LIMIT 5000`.
- `SqlCopilotService.preview(period_key, object_key, user_prompt, scenario_key)`:
  - Verify `object_key` exists in `DataObjectService`.
  - Generate SQL from deterministic templates:
    - `quality_structure_gaps`: `select gap_type, severity, display_name, summary, suggested_action from quality_structure_gaps where period_key = '{period_key}' order by severity desc, display_name limit 200`
    - `catalog_question_nodes`: `select display_name, analysis_level, business_domain, parent_question_id, confidence from catalog_question_nodes where period_key = '{period_key}' order by ordinal limit 200`
    - `fact_answer_long`: `select source_id, business_domain, survey_path, question_text, answer_kind, answer_value, text_value, node_state from fact_answer_long where period_key = '{period_key}' limit 200`
    - `catalog_question_edges`: `select source_display_name, target_display_name, edge_type, condition, confidence from catalog_question_edges where period_key = '{period_key}' limit 200`
    - `llm_task_trace`: `select task_id, task_key, status, model_provider, model_name, created_at from llm_task_trace where period_key = '{period_key}' order by created_at desc limit 200`
  - Return explanation in Chinese and include warnings when user asks for execution or mutation.

- [ ] **Step 5: Add API endpoint**

In `src/nps_platform/api/routes_workbench.py`:

```python
def sql_copilot_service() -> SqlCopilotService:
    return SqlCopilotService(Settings().database_url)


@router.post(
    "/months/{period_key}/sql-copilot/preview",
    response_model=SqlCopilotResponse,
)
def preview_sql_copilot(period_key: str, request: SqlCopilotRequest) -> SqlCopilotResponse:
    try:
        return sql_copilot_service().preview(
            period_key=period_key,
            object_key=request.object_key,
            user_prompt=request.user_prompt,
            scenario_key=request.scenario_key,
        )
    except ValueError as exc:
        raise not_found(exc) from exc
```

- [ ] **Step 6: Add API test**

Append to `tests/test_workbench_api.py`:

```python
def test_sql_copilot_preview_api_returns_safe_sql():
    client = TestClient(create_app())

    response = client.post(
        "/api/months/2025-09/sql-copilot/preview",
        json={
            "object_key": "quality_structure_gaps",
            "scenario_key": "structure_gaps",
            "user_prompt": "找出当前月份问卷结构缺口",
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["safety"]["allowed"] is True
    assert "2025-09" in payload["generated_sql"]
```

- [ ] **Step 7: Run tests**

```bash
uv run pytest tests/test_sql_copilot.py tests/test_workbench_api.py -q
```

Expected: pass.

- [ ] **Step 8: Commit**

```bash
git add src/nps_platform/services/sql_copilot.py src/nps_platform/schemas/workbench.py src/nps_platform/api/routes_workbench.py tests/test_sql_copilot.py tests/test_workbench_api.py
git commit -m "feat: add sql copilot preview"
```

---

### Task 5: Frontend Board Matrix and No-Dead-End Workbench

**Files:**
- Create: `frontend/src/components/analysis/BoardObjectMatrix.tsx`
- Create: `frontend/src/components/analysis/EmbeddedMetricCell.tsx`
- Create: `frontend/src/components/analysis/CapabilityChips.tsx`
- Create: `frontend/src/components/analysis/ObjectContextBar.tsx`
- Create: `frontend/src/components/analysis/DrilldownOrRelatedPanel.tsx`
- Modify: `frontend/src/types/workbench.ts`
- Modify: `frontend/src/api.ts`
- Modify: `frontend/src/App.tsx`
- Modify: `frontend/src/components/MonthDashboardPage.tsx`
- Modify: `frontend/src/components/BoardWorkbenchPage.tsx`
- Modify: `frontend/src/styles.css`

- [ ] **Step 1: Add frontend types and API functions**

In `frontend/src/types/workbench.ts`, add:

```ts
export type StructureGap = {
  gap_key: string;
  period_key: string;
  question_id?: string | null;
  display_name: string;
  analysis_level?: string | null;
  business_domain?: string | null;
  gap_type: string;
  severity: string;
  summary: string;
  suggested_action: string;
  evidence: Record<string, unknown>;
};

export type RelatedAnalysisObjectsResponse = {
  period_key: string;
  selected_object_id: string;
  direct_children: AnalysisObjectSummary[];
  related_objects: AnalysisObjectSummary[];
  structure_gaps: StructureGap[];
};
```

In `frontend/src/api.ts`, import the type and add:

```ts
export function fetchRelatedAnalysisObjects(periodKey: string, objectId: string) {
  return fetchJson<RelatedAnalysisObjectsResponse>(
    `/api/months/${encodeURIComponent(periodKey)}/analysis-objects/${encodeURIComponent(objectId)}/related`,
    "Failed to fetch related analysis objects",
  );
}
```

- [ ] **Step 2: Create visual board matrix components**

Create `frontend/src/components/analysis/EmbeddedMetricCell.tsx`:

```tsx
type EmbeddedMetricCellProps = {
  npsLike?: number | null;
  mean?: number | null;
  sample?: number | null;
  promoter?: number | null;
  passive?: number | null;
  detractor?: number | null;
};

export function EmbeddedMetricCell({
  npsLike,
  mean,
  sample,
  promoter,
  passive,
  detractor,
}: EmbeddedMetricCellProps) {
  const value = typeof npsLike === "number" && Number.isFinite(npsLike) ? Math.round(npsLike * 100) : null;
  const width = value === null ? 0 : Math.max(0, Math.min(100, value + 100) / 2);
  return (
    <div className="embedded-metric">
      <div className="embedded-metric__top">
        <strong>{value === null ? "-" : value}</strong>
        <span>均值 {formatNumber(mean)} · 样本 {formatNumber(sample)}</span>
      </div>
      <div className="embedded-metric__track" aria-hidden="true">
        <span style={{ width: `${width}%` }} />
      </div>
      <div className="embedded-metric__split">
        <span>P {formatNumber(promoter)}</span>
        <span>Pa {formatNumber(passive)}</span>
        <span>D {formatNumber(detractor)}</span>
      </div>
    </div>
  );
}

function formatNumber(value: unknown) {
  return typeof value === "number" && Number.isFinite(value)
    ? new Intl.NumberFormat("zh-CN").format(value)
    : "-";
}
```

Create `CapabilityChips.tsx` to render chips from `has_score`, `has_choice`, `has_text`, `answered_count`, `relatedCount`, and `gapCount`.

Create `BoardObjectMatrix.tsx` with `<button className="board-matrix-row">` rows instead of AG Grid. Each row shows path, embedded metric, sample status, capability chips, structure summary, and action text.

- [ ] **Step 3: Replace month dashboard board AG Grid**

Modify `frontend/src/components/MonthDashboardPage.tsx`:

- Remove `ColDef`, `ValueFormatterParams`, and `AnalyticsGrid` imports.
- Keep `UniversalChart` only if used inside matrix or remove the duplicate chart.
- Render one panel titled `同级板块对象矩阵`.
- Pass `boardRows`, `boardMetricById`, and `onSelectBoard` to `BoardObjectMatrix`.

Acceptance:

- The page no longer has a separate `板块 NPS 化指标` chart and `板块对象` AG Grid for the same board level.
- The matrix preserves all board actions.

- [ ] **Step 4: Add related object loading in App**

Modify `frontend/src/App.tsx`:

- Add query using `fetchRelatedAnalysisObjects(selectedMonth, selectedBoardId)`.
- Reset related data when selected month or board changes.
- Pass `relatedObjects`, `relatedLoading`, and `relatedError` into `BoardWorkbenchPage`.

- [ ] **Step 5: Replace board workbench drilldown AG Grid**

Modify `frontend/src/components/BoardWorkbenchPage.tsx`:

- Remove the AG Grid import and column definitions.
- Add `ObjectContextBar` with month, breadcrumb, sample status, current domain, child count, related count, gap count.
- Add `DrilldownOrRelatedPanel`:
  - shows `related.direct_children` first;
  - if none, shows `related.related_objects` with `未确认归属`;
  - if both empty, shows buttons/text for raw data and structure gaps;
  - clicking any object calls `onSelectObject`.
- Keep `AnalysisObjectDetailPanel`.
- Keep same-level reference visual but make it compact and below the detail.

- [ ] **Step 6: Add CSS**

In `frontend/src/styles.css`, add classes:

- `.board-matrix`
- `.board-matrix-row`
- `.embedded-metric`
- `.embedded-metric__track`
- `.capability-chips`
- `.object-context-bar`
- `.drilldown-panel`
- `.related-object-card`
- `.governance-gap-list`

Visual constraints:

- Light mode.
- Vertical-first use of page space.
- No nested cards inside cards.
- Board rows use full-width bands with subtle dividers.
- Text wraps inside chips and buttons without overflow.

- [ ] **Step 7: Build frontend**

```bash
cd frontend && npm run build
```

Expected: build succeeds.

- [ ] **Step 8: Browser verify multi-module navigation**

With backend and frontend running:

- Open `http://127.0.0.1:5175/`.
- Verify dashboard shows `同级板块对象矩阵`.
- Click `销售服务`; verify there is no `暂无直属下钻对象` dead end and related/or fallback rows are visible.
- Click `交付服务`; verify related/or fallback rows are visible.
- Click `售后服务`; verify related/or fallback rows are visible.
- Click `产品体验`; verify multiple product sub-domains still appear.
- Verify `品牌形象` shows no-sample or not-comparable state when applicable.

- [ ] **Step 9: Commit**

```bash
git add frontend/src/components/analysis frontend/src/types/workbench.ts frontend/src/api.ts frontend/src/App.tsx frontend/src/components/MonthDashboardPage.tsx frontend/src/components/BoardWorkbenchPage.tsx frontend/src/styles.css
git commit -m "feat: add level aware board workbench"
```

---

### Task 6: Frontend Raw Data Object Workbench and SQL Copilot

**Files:**
- Create: `frontend/src/components/raw-data/DataObjectCatalog.tsx`
- Create: `frontend/src/components/raw-data/DataObjectDetailPanel.tsx`
- Create: `frontend/src/components/raw-data/SqlCopilotPanel.tsx`
- Modify: `frontend/src/types/workbench.ts`
- Modify: `frontend/src/api.ts`
- Modify: `frontend/src/App.tsx`
- Modify: `frontend/src/components/RawDataBrowserPage.tsx`
- Modify: `frontend/src/styles.css`

- [ ] **Step 1: Add frontend types and API functions**

In `frontend/src/types/workbench.ts`, add:

```ts
export type DataObjectField = {
  name: string;
  type: string;
  description: string;
  source: string;
  nullable: boolean;
};

export type DataObjectSummary = {
  key: string;
  title: string;
  schema_group: string;
  mission: string;
  grain: string;
  default_sort: string[];
};

export type DataObjectDetail = DataObjectSummary & {
  logic: string;
  source_tables: string[];
  fields: DataObjectField[];
  warnings: string[];
  sample_prompts: string[];
};

export type DataObjectRowsPage = {
  period_key: string;
  object_key: string;
  total: number;
  limit: number;
  offset: number;
  rows: Array<Record<string, unknown>>;
};

export type SqlCopilotRequest = {
  object_key: string;
  user_prompt: string;
  scenario_key?: string | null;
};

export type SqlCopilotResponse = {
  period_key: string;
  object_key: string;
  scenario_key?: string | null;
  generated_sql: string;
  explanation: string;
  used_objects: string[];
  filters: string[];
  warnings: string[];
  safety: {
    allowed: boolean;
    reasons: string[];
    normalized_sql: string;
  };
};
```

In `frontend/src/api.ts`, add:

```ts
export function fetchDataObjects(periodKey: string) {
  return fetchJson<DataObjectSummary[]>(
    `/api/months/${encodeURIComponent(periodKey)}/data-objects`,
    "Failed to fetch data objects",
  );
}

export function fetchDataObjectDetail(periodKey: string, objectKey: string) {
  return fetchJson<DataObjectDetail>(
    `/api/months/${encodeURIComponent(periodKey)}/data-objects/${encodeURIComponent(objectKey)}`,
    "Failed to fetch data object detail",
  );
}

export function fetchDataObjectRows(periodKey: string, objectKey: string, params?: { limit?: number; offset?: number }) {
  const search = new URLSearchParams();
  if (params?.limit) search.set("limit", String(params.limit));
  if (params?.offset) search.set("offset", String(params.offset));
  const suffix = search.toString() ? `?${search.toString()}` : "";
  return fetchJson<DataObjectRowsPage>(
    `/api/months/${encodeURIComponent(periodKey)}/data-objects/${encodeURIComponent(objectKey)}/rows${suffix}`,
    "Failed to fetch data object rows",
  );
}

export async function previewSqlCopilot(periodKey: string, payload: SqlCopilotRequest) {
  const response = await fetch(`${API_BASE}/api/months/${encodeURIComponent(periodKey)}/sql-copilot/preview`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || "Failed to preview SQL");
  }
  return response.json() as Promise<SqlCopilotResponse>;
}
```

- [ ] **Step 2: Add App state and queries**

Modify `frontend/src/App.tsx`:

- Default selected data object: `quality_structure_gaps`.
- Query catalog, detail, and rows for the selected month/object.
- Provide a mutation or callback for `previewSqlCopilot`.
- Pass catalog, detail, rows, loading states, selected object key, and Copilot callback into `RawDataBrowserPage`.

- [ ] **Step 3: Create raw data object components**

Create `DataObjectCatalog.tsx`:

- Group objects by `schema_group`.
- Render buttons with title, mission, grain.
- Selected item uses a clear active state.

Create `DataObjectDetailPanel.tsx`:

- Show mission, logic, source tables, warnings, sample prompts.
- Render field dictionary as a compact traditional table.

Create `SqlCopilotPanel.tsx`:

- Right-side chat-like panel.
- Top shows scenario prompt buttons:
  - `解释当前数据对象能回答什么问题`
  - `找出当前月份问卷结构缺口`
  - `查询某板块下所有主观反馈题`
  - `验证某个 NPS 化指标的样本来源`
  - `生成用于查看销售服务主观反馈的只读 SQL`
- Composer is a textarea and submit button.
- Result shows generated SQL, explanation, used objects, filters, warnings, and safety status.
- The component labels this as `SQL Copilot 预览` and does not claim arbitrary execution.

- [ ] **Step 4: Rebuild RawDataBrowserPage**

Modify `frontend/src/components/RawDataBrowserPage.tsx`:

- Replace the single long-table page with a three-column database object workbench:
  - left: `DataObjectCatalog`
  - center: selected object rows in `AnalyticsGrid`
  - right: `DataObjectDetailPanel` and `SqlCopilotPanel`
- Keep CSV download for the current rows.
- Generate AG Grid columns dynamically from row keys:

```tsx
const columns = useMemo<ColDef<Record<string, unknown>>[]>(
  () =>
    Object.keys(rows[0] ?? {}).map((key) => ({
      field: key,
      headerName: key,
      minWidth: key.includes("text") || key.includes("summary") ? 240 : 140,
      flex: key.includes("text") || key.includes("summary") ? 1 : undefined,
      valueFormatter: (params) => formatCell(params.value),
    })),
  [rows],
);
```

- Default empty state says `请选择数据库对象或等待样例数据加载`.

- [ ] **Step 5: Add CSS**

In `frontend/src/styles.css`, add:

- `.raw-object-workbench`
- `.data-object-catalog`
- `.data-object-button`
- `.data-object-grid-panel`
- `.data-object-detail`
- `.field-dictionary`
- `.sql-copilot`
- `.sql-copilot__messages`
- `.sql-copilot__composer`
- `.sql-code-block`

Layout constraints:

- Use vertical scrolling inside the center grid and right panel.
- Avoid spreading content too far horizontally.
- Keep the right Copilot panel readable at common desktop widths.

- [ ] **Step 6: Build frontend**

```bash
cd frontend && npm run build
```

Expected: build succeeds.

- [ ] **Step 7: Browser verify raw data workbench**

With backend and frontend running:

- Open raw data page.
- Default object is `quality_structure_gaps`.
- Switch to `catalog_question_nodes`, verify field dictionary and row grid update.
- Switch to `fact_answer_long`, verify long-table row data appears.
- Click Copilot prompt `找出当前月份问卷结构缺口`, verify SQL includes the current month and safety status is allowed.
- Download current CSV and verify the file name contains selected month and object key.

- [ ] **Step 8: Commit**

```bash
git add frontend/src/components/raw-data frontend/src/types/workbench.ts frontend/src/api.ts frontend/src/App.tsx frontend/src/components/RawDataBrowserPage.tsx frontend/src/styles.css
git commit -m "feat: add raw data object copilot"
```

---

### Task 7: End-to-End Verification and Review Fixes

**Files:**
- Modify files only when verification finds concrete issues.
- Test command outputs are used as evidence in the final response.

- [ ] **Step 1: Run backend focused test suite**

```bash
uv run pytest tests/test_analysis_hierarchy.py tests/test_survey_builder.py tests/test_structure_gaps.py tests/test_data_objects.py tests/test_sql_copilot.py tests/test_workbench_api.py -q
```

Expected: pass.

- [ ] **Step 2: Run full backend test suite**

```bash
uv run pytest -q
```

Expected: pass.

- [ ] **Step 3: Run frontend build**

```bash
cd frontend && npm run build
```

Expected: TypeScript and Vite build complete. Chunk-size warnings are acceptable; TypeScript errors are not acceptable.

- [ ] **Step 4: Start or confirm local services**

If backend is not running:

```bash
uv run uvicorn nps_platform.api.app:create_app --factory --host 127.0.0.1 --port 8000
```

If frontend is not running:

```bash
cd frontend && npm run dev -- --port 5175
```

Do not leave a new terminal session running without noting the URL and log path.

- [ ] **Step 5: API smoke check**

```bash
curl -s http://127.0.0.1:8000/api/months/2025-09/data-objects | python -m json.tool | sed -n '1,140p'
curl -s http://127.0.0.1:8000/api/months/2025-09/structure-gaps | python -m json.tool | sed -n '1,160p'
curl -s -X POST http://127.0.0.1:8000/api/months/2025-09/sql-copilot/preview \
  -H 'Content-Type: application/json' \
  -d '{"object_key":"quality_structure_gaps","scenario_key":"structure_gaps","user_prompt":"找出当前月份问卷结构缺口"}' \
  | python -m json.tool | sed -n '1,160p'
```

Expected: JSON responses with curated objects, structure gaps, and safe SQL.

- [ ] **Step 6: Browser verify required modules**

Use the in-app browser at `http://127.0.0.1:5175/`.

Verify:

- Dashboard uses one `同级板块对象矩阵`.
- `销售服务` has direct or related objects and no dead end.
- `交付服务` has direct or related objects and no dead end.
- `售后服务` has direct or related objects and no dead end.
- `产品体验` still shows multiple sub-domain objects.
- `品牌形象` displays no-sample or low-sample state when there are no answers.
- Raw data default is `quality_structure_gaps`.
- SQL Copilot preview generates safe SQL with current month filter.

- [ ] **Step 7: Commit verification fixes**

If files were modified during verification:

```bash
git add <modified-files>
git commit -m "fix: polish structure data workbench"
```

If no files changed, do not create an empty commit.

- [ ] **Step 8: Final status**

Run:

```bash
git status --short
git log --oneline -5
```

Expected: working tree clean except intentionally uncommitted runtime logs or ignored files.
