# NPS P0 System Redesign Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the P0 NPS system redesign around month-first analysis, questionnaire reverse engineering, level-aware analysis objects, readable raw answer validation, Prism-grade charts/tables, and transparent traditional-model/LLM Harness nodes.

**Architecture:** Keep PostgreSQL as the source of stored facts, configs, model runs, and analysis results. Python services infer questionnaire structure, construct level-aware analysis objects, compute NPS-like metrics, expose month/dashboard/workbench/raw-answer/Harness APIs, and persist model outputs. React renders a light-mode business backend with month dashboard, board workbench, survey context, raw data browser, and attached Harness drawers using ECharts, AG Grid, and React Flow.

**Tech Stack:** FastAPI, SQLAlchemy, Alembic, PostgreSQL, Pydantic, pandas/openpyxl importer, scipy/scikit-learn analysis services, React, TypeScript, Vite, ECharts, AG Grid, React Flow, pytest, browser validation.

---

## Scope Check

The confirmed spec spans data semantics, APIs, UI, traditional models, LLM, and Harness transparency. These are dependent subsystems, not independent products: the UI depends on month and analysis-object APIs; raw answer verification depends on the answer facts; Harness depends on model runs. This plan keeps them in one sequence but splits implementation into four testable slices:

1. Data and semantic contract.
2. Metrics and month dashboard APIs.
3. Drilldown workbench and raw answer browser.
4. AI/model Harness and frontend validation.

Each task should end in a commit. Run the listed tests before committing.

---

## File Structure

### Backend Models And Migrations

- Modify `src/nps_platform/models/core.py`
  - Add analysis hierarchy metadata to `QuestionNode`.
  - Add `SurveyQuestionLink` for cross-month questionnaire evolution.
- Create `alembic/versions/20260516_0002_p0_analysis_contract.py`
  - Add columns and table for P0 questionnaire/analysis semantics.
- Modify `src/nps_platform/constants.py`
  - Add month field aliases and reserved attribute keys.

### Import And Inference

- Modify `src/nps_platform/initialization.py`
  - Import the first sheet by default.
  - Treat `提交月份` as the primary business month.
  - Stop depending on sheet name for analysis scope identity.
  - Persist analysis metadata on every `QuestionNode`.
- Modify `src/nps_platform/cli.py`
  - Add `--sheet-index`.
  - Make `--period-key` optional for real monthly files.
- Modify `src/nps_platform/inference/question_rules.py`
  - Expand `QuestionProfile` with `analysis_level`, `parent_display_name`, `comparable_group`, `survey_path`, `business_domain`.
- Create `src/nps_platform/inference/analysis_hierarchy.py`
  - Encapsulate rules that convert column names and inferred profiles into analysis hierarchy metadata.
- Modify `src/nps_platform/inference/survey_builder.py`
  - Apply hierarchy metadata to all inferred nodes.

### Backend Schemas, Services, Routes

- Modify `src/nps_platform/schemas/workbench.py`
  - Add P0 response schemas for months, analysis objects, dashboard metrics, survey context views, raw answer rows, and Harness traces.
- Create `src/nps_platform/services/months.py`
  - Month list and dashboard summary service.
- Create `src/nps_platform/services/analysis_objects.py`
  - Level-aware analysis object inventory and drilldown service.
- Create `src/nps_platform/services/raw_answers.py`
  - Readable answer long-table and grouped-answer service.
- Create `src/nps_platform/services/survey_context.py`
  - Original survey rendering, path graph, and change history service.
- Create `src/nps_platform/services/model_runs.py`
  - Model run and Harness trace service.
- Modify `src/nps_platform/services/workbench.py`
  - Keep compatibility routes, but reuse the new services internally.
- Modify `src/nps_platform/api/routes_workbench.py`
  - Add P0 API endpoints under `/api`.

### Analysis And LLM

- Create `src/nps_platform/analysis/driver_suite.py`
  - Pearson, Spearman, OLS/Ridge, VIF, Shapley-ready contribution records, and bootstrap stability output.
- Create `src/nps_platform/llm/subjective_pipeline.py`
  - One-month-one-open-question LLM task builder and parser.
- Modify `src/nps_platform/llm/semantic_tasks.py`
  - Reuse the new structured output schema.
- Modify `src/nps_platform/llm/providers.py`
  - Keep DeepSeek-compatible OpenAI-style provider transparent.

### Tests

- Create `tests/test_p0_import_months.py`
- Create `tests/test_analysis_hierarchy.py`
- Create `tests/test_p0_month_dashboard.py`
- Create `tests/test_raw_answers.py`
- Create `tests/test_survey_context.py`
- Create `tests/test_driver_suite.py`
- Create `tests/test_subjective_pipeline.py`
- Modify existing `tests/test_workbench_services.py`
- Modify existing `tests/test_workbench_api.py`

### Frontend

- Modify `frontend/package.json`
  - Add ECharts and AG Grid packages.
- Modify `frontend/src/types/workbench.ts`
  - Add P0 API response types.
- Modify `frontend/src/api.ts`
  - Add P0 fetchers.
- Create `frontend/src/components/charts/UniversalChart.tsx`
  - ECharts wrapper inspired by Prism.
- Create `frontend/src/components/charts/chartTypes.ts`
- Create `frontend/src/components/grid/AnalyticsGrid.tsx`
  - AG Grid wrapper.
- Create `frontend/src/components/ui/Tabs.tsx`
- Create `frontend/src/components/ui/Drawer.tsx`
- Create `frontend/src/components/MonthDashboardPage.tsx`
- Create `frontend/src/components/BoardWorkbenchPage.tsx`
- Create `frontend/src/components/SurveyContextDrawer.tsx`
- Create `frontend/src/components/RawDataBrowserPage.tsx`
- Modify `frontend/src/components/HarnessDrawer.tsx`
- Modify `frontend/src/components/Layout.tsx`
- Modify `frontend/src/App.tsx`
- Modify `frontend/src/styles.css`

---

## Task 1: Add P0 Data Contract To Database Models

**Files:**
- Modify: `src/nps_platform/models/core.py`
- Create: `alembic/versions/20260516_0002_p0_analysis_contract.py`
- Modify: `tests/test_db_metadata.py`

- [ ] **Step 1: Write failing metadata test**

Add this test to `tests/test_db_metadata.py`:

```python
from nps_platform.models.core import QuestionNode, SurveyQuestionLink


def test_question_node_has_p0_analysis_contract_columns():
    columns = QuestionNode.__table__.columns

    assert "analysis_level" in columns
    assert "parent_question_id" in columns
    assert "comparable_group" in columns
    assert "business_domain" in columns
    assert "survey_path_json" in columns


def test_survey_question_link_table_exists():
    assert SurveyQuestionLink.__tablename__ == "survey_question_link"
    columns = SurveyQuestionLink.__table__.columns

    assert "source_question_id" in columns
    assert "target_question_id" in columns
    assert "link_type" in columns
    assert "confidence" in columns
    assert "evidence_json" in columns
```

- [ ] **Step 2: Run metadata test to verify it fails**

Run:

```bash
PYTHONPATH=src $HOME/.base-env/bin/pytest tests/test_db_metadata.py::test_question_node_has_p0_analysis_contract_columns tests/test_db_metadata.py::test_survey_question_link_table_exists -q
```

Expected: fail because `QuestionNode` lacks the new columns and `SurveyQuestionLink` is not defined.

- [ ] **Step 3: Extend core models**

In `src/nps_platform/models/core.py`, add `Index` to the SQLAlchemy import:

```python
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Index, Integer, String, Text, UniqueConstraint
```

Add these fields to `QuestionNode` after `evidence_json`:

```python
    analysis_level: Mapped[str] = mapped_column(String(64), default="question", nullable=False)
    parent_question_id: Mapped[str | None] = mapped_column(ForeignKey("core.question_node.id"))
    comparable_group: Mapped[str | None] = mapped_column(String(128))
    business_domain: Mapped[str | None] = mapped_column(String(128))
    survey_path_json: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
```

Add this class after `QuestionEdge`:

```python
class SurveyQuestionLink(Base):
    __tablename__ = "survey_question_link"
    __table_args__ = (
        UniqueConstraint(
            "source_question_id",
            "target_question_id",
            "link_type",
            name="uq_survey_question_link_source_target_type",
        ),
        Index("ix_survey_question_link_target", "target_question_id"),
        {"schema": "core"},
    )

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    source_question_id: Mapped[str] = mapped_column(ForeignKey("core.question_node.id"), nullable=False)
    target_question_id: Mapped[str] = mapped_column(ForeignKey("core.question_node.id"), nullable=False)
    link_type: Mapped[str] = mapped_column(String(64), nullable=False)
    confidence: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    evidence_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
```

- [ ] **Step 4: Add Alembic migration**

Create `alembic/versions/20260516_0002_p0_analysis_contract.py`:

```python
"""add p0 analysis contract

Revision ID: 20260516_0002
Revises: 20260515_0001
Create Date: 2026-05-16
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "20260516_0002"
down_revision = "20260515_0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "question_node",
        sa.Column("analysis_level", sa.String(length=64), nullable=False, server_default="question"),
        schema="core",
    )
    op.add_column(
        "question_node",
        sa.Column("parent_question_id", postgresql.UUID(as_uuid=False), nullable=True),
        schema="core",
    )
    op.add_column(
        "question_node",
        sa.Column("comparable_group", sa.String(length=128), nullable=True),
        schema="core",
    )
    op.add_column(
        "question_node",
        sa.Column("business_domain", sa.String(length=128), nullable=True),
        schema="core",
    )
    op.add_column(
        "question_node",
        sa.Column(
            "survey_path_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        schema="core",
    )
    op.create_foreign_key(
        "fk_question_node_parent_question_id",
        "question_node",
        "question_node",
        ["parent_question_id"],
        ["id"],
        source_schema="core",
        referent_schema="core",
    )
    op.create_table(
        "survey_question_link",
        sa.Column("id", postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column("source_question_id", postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column("target_question_id", postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column("link_type", sa.String(length=64), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("evidence_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.ForeignKeyConstraint(["source_question_id"], ["core.question_node.id"]),
        sa.ForeignKeyConstraint(["target_question_id"], ["core.question_node.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "source_question_id",
            "target_question_id",
            "link_type",
            name="uq_survey_question_link_source_target_type",
        ),
        schema="core",
    )
    op.create_index(
        "ix_survey_question_link_target",
        "survey_question_link",
        ["target_question_id"],
        schema="core",
    )


def downgrade() -> None:
    op.drop_index("ix_survey_question_link_target", table_name="survey_question_link", schema="core")
    op.drop_table("survey_question_link", schema="core")
    op.drop_constraint(
        "fk_question_node_parent_question_id",
        "question_node",
        schema="core",
        type_="foreignkey",
    )
    op.drop_column("question_node", "survey_path_json", schema="core")
    op.drop_column("question_node", "business_domain", schema="core")
    op.drop_column("question_node", "comparable_group", schema="core")
    op.drop_column("question_node", "parent_question_id", schema="core")
    op.drop_column("question_node", "analysis_level", schema="core")
```

- [ ] **Step 5: Verify metadata and migration**

Run:

```bash
PYTHONPATH=src $HOME/.base-env/bin/pytest tests/test_db_metadata.py -q
alembic upgrade head
```

Expected: pytest passes; Alembic upgrades local PostgreSQL to revision `20260516_0002`.

- [ ] **Step 6: Commit**

```bash
git add src/nps_platform/models/core.py alembic/versions/20260516_0002_p0_analysis_contract.py tests/test_db_metadata.py
git commit -m "feat: add P0 questionnaire analysis contract"
```

---

## Task 2: Implement Month-First Import And First-Sheet Initialization

**Files:**
- Modify: `src/nps_platform/constants.py`
- Modify: `src/nps_platform/initialization.py`
- Modify: `src/nps_platform/cli.py`
- Create: `tests/test_p0_import_months.py`

- [ ] **Step 1: Write failing tests for month-first initialization**

Create `tests/test_p0_import_months.py`:

```python
from pathlib import Path

from nps_platform.constants import RESPONSE_MONTH_COLUMN
from nps_platform.importers.excel_importer import inspect_workbook
from nps_platform.initialization import (
    build_initialization_preview,
    select_analysis_sheet,
    unique_months_from_sheet,
)


def test_first_sheet_is_default_analysis_sheet_for_npx_workbook():
    workbook = inspect_workbook(Path("npx.xlsx"))

    sheet = select_analysis_sheet(workbook, sheet_name=None, sheet_index=0)

    assert sheet.sheet_name == workbook.sheets[0].sheet_name
    assert RESPONSE_MONTH_COLUMN in [column.column_name for column in sheet.columns]


def test_unique_months_are_read_from_submission_month_column():
    workbook = inspect_workbook(Path("npx.xlsx"))
    sheet = select_analysis_sheet(workbook, sheet_name=None, sheet_index=0)

    months = unique_months_from_sheet(sheet)

    assert len(months) >= 1
    assert all(isinstance(month, str) and month for month in months)
    assert "90d" not in months


def test_initialization_preview_uses_months_instead_of_fixed_period_key():
    workbook = inspect_workbook(Path("npx.xlsx"))

    preview = build_initialization_preview(
        workbook,
        sheet_name=None,
        sheet_index=0,
        period_key=None,
    )

    assert preview["analysis"]["period_key"] == "multi_month"
    assert preview["analysis"]["month_column"] == RESPONSE_MONTH_COLUMN
    assert preview["analysis"]["detected_month_count"] >= 1
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
PYTHONPATH=src $HOME/.base-env/bin/pytest tests/test_p0_import_months.py -q
```

Expected: fail because `select_analysis_sheet` and `unique_months_from_sheet` do not exist, and `build_initialization_preview` does not accept `sheet_index` or nullable `period_key`.

- [ ] **Step 3: Add month constants**

Modify `src/nps_platform/constants.py`:

```python
RESPONSE_MONTH_COLUMN = "提交月份"
MONTH_COLUMN_CANDIDATES = (RESPONSE_MONTH_COLUMN, "月份", "提交月", "分析月份")

SOURCE_ATTRIBUTE_COLUMNS = {"SourceID", "车辆型号", RESPONSE_MONTH_COLUMN}
```

- [ ] **Step 4: Add sheet and month helpers**

In `src/nps_platform/initialization.py`, import `MONTH_COLUMN_CANDIDATES`:

```python
from nps_platform.constants import MONTH_COLUMN_CANDIDATES, RESPONSE_MONTH_COLUMN, SOURCE_ATTRIBUTE_COLUMNS
```

Add these helpers near `select_sheet`:

```python
def select_analysis_sheet(
    workbook: WorkbookProfile,
    *,
    sheet_name: str | None,
    sheet_index: int = 0,
) -> SheetProfile:
    if sheet_name:
        return select_sheet(workbook, sheet_name)
    try:
        return workbook.sheets[sheet_index]
    except IndexError as exc:
        raise ValueError(
            f"Workbook has {len(workbook.sheets)} sheet(s), cannot select sheet index {sheet_index}"
        ) from exc


def month_column_name(sheet: SheetProfile) -> str:
    column_names = {column.column_name for column in sheet.columns}
    for candidate in MONTH_COLUMN_CANDIDATES:
        if candidate in column_names:
            return candidate
    raise ValueError(
        "Workbook sheet does not contain a recognized month column. "
        f"Expected one of: {', '.join(MONTH_COLUMN_CANDIDATES)}"
    )


def unique_months_from_sheet(sheet: SheetProfile) -> list[str]:
    month_column = month_column_name(sheet)
    months = {
        str(row.get(month_column)).strip()
        for row in sheet.rows
        if row.get(month_column) is not None and str(row.get(month_column)).strip()
    }
    return sorted(months)


def _effective_period_key(sheet: SheetProfile, period_key: str | None) -> str:
    if period_key:
        return period_key
    months = unique_months_from_sheet(sheet)
    return months[0] if len(months) == 1 else "multi_month"
```

- [ ] **Step 5: Update preview and initialization signatures**

Change `build_initialization_preview` signature:

```python
def build_initialization_preview(
    workbook: WorkbookProfile,
    sheet_name: str | None = None,
    period_key: str | None = None,
    sheet_index: int = 0,
) -> dict[str, Any]:
```

Inside it, replace sheet selection and period handling:

```python
    sheet = select_analysis_sheet(workbook, sheet_name=sheet_name, sheet_index=sheet_index)
    effective_period_key = _effective_period_key(sheet, period_key)
    selected_workbook = _selected_sheet_workbook(workbook, sheet)
    structure = build_survey_structure(sheet, period_key=effective_period_key)
    subjective_texts = _text_values(sheet.rows, ENDURANCE_DISSATISFACTION_COL)
    detected_months = unique_months_from_sheet(sheet)
    detected_month_column = month_column_name(sheet)
```

In the returned `analysis` object, include:

```python
        "analysis": {
            "period_key": effective_period_key,
            "sheet_name": sheet.sheet_name,
            "month_column": detected_month_column,
            "detected_months": detected_months,
            "detected_month_count": len(detected_months),
            "llm_subjective_text_count": len(subjective_texts),
        },
```

Change `initialize_database` signature:

```python
def initialize_database(
    settings: Settings | None = None,
    *,
    excel_path: Path | None = None,
    period_key: str | None = None,
    sheet_name: str | None = None,
    sheet_index: int = 0,
    reset: bool = True,
) -> dict[str, Any]:
```

Replace analysis sheet selection:

```python
    analysis_sheet = select_analysis_sheet(workbook, sheet_name=sheet_name, sheet_index=sheet_index)
    effective_period_key = _effective_period_key(analysis_sheet, period_key)
```

Pass `effective_period_key` into preview, survey structure, and analysis result calls.

- [ ] **Step 6: Update CLI**

In `src/nps_platform/cli.py`, change `init_data` options:

```python
    period_key: str | None = typer.Option(None, "--period-key"),
    sheet_name: str | None = typer.Option(None, "--sheet-name"),
    sheet_index: int = typer.Option(0, "--sheet-index"),
```

Pass `sheet_index=sheet_index` into both preview and initialization calls.

- [ ] **Step 7: Verify import tests**

Run:

```bash
PYTHONPATH=src $HOME/.base-env/bin/pytest tests/test_p0_import_months.py tests/test_initialization.py tests/test_workbench_services.py -q
```

Expected: all selected tests pass.

- [ ] **Step 8: Reinitialize local data from `npx.xlsx`**

Run:

```bash
PYTHONPATH=src $HOME/.base-env/bin/nps init-data --path npx.xlsx --sheet-index 0 --reset
```

Expected: JSON output shows `analysis.month_column` as `提交月份`, `detected_month_count >= 1`, and database IDs under `database`.

- [ ] **Step 9: Commit**

```bash
git add src/nps_platform/constants.py src/nps_platform/initialization.py src/nps_platform/cli.py tests/test_p0_import_months.py
git commit -m "feat: import NPS data by business month"
```

---

## Task 3: Infer Level-Aware Analysis Hierarchy

**Files:**
- Modify: `src/nps_platform/inference/question_rules.py`
- Create: `src/nps_platform/inference/analysis_hierarchy.py`
- Modify: `src/nps_platform/inference/survey_builder.py`
- Modify: `src/nps_platform/initialization.py`
- Create: `tests/test_analysis_hierarchy.py`

- [ ] **Step 1: Write failing hierarchy tests**

Create `tests/test_analysis_hierarchy.py`:

```python
from nps_platform.inference.analysis_hierarchy import infer_analysis_metadata
from nps_platform.inference.question_rules import infer_question_profile


def test_overall_score_is_root_analysis_object():
    profile = infer_question_profile(
        "综合您的整体体验，您有多大可能推荐阿维塔？",
        [10, 9, 8, 6],
    )

    metadata = infer_analysis_metadata(profile)

    assert metadata.analysis_level == "overall"
    assert metadata.parent_display_name is None
    assert metadata.comparable_group == "overall"
    assert metadata.survey_path == ["总体体验评分"]


def test_product_score_is_same_level_board_object():
    profile = infer_question_profile("产品体验", [10, 9, 8, 7])

    metadata = infer_analysis_metadata(profile)

    assert metadata.analysis_level == "board"
    assert metadata.parent_display_name == "总体体验评分"
    assert metadata.comparable_group == "board_nps_like"
    assert metadata.business_domain == "产品体验"


def test_endurance_score_is_child_domain_object():
    profile = infer_question_profile("续航补能是否满意", [10, 8, 6])

    metadata = infer_analysis_metadata(profile)

    assert metadata.analysis_level == "sub_domain"
    assert metadata.parent_display_name == "产品体验评分"
    assert metadata.comparable_group == "product_sub_domain_nps_like"
    assert metadata.survey_path == ["总体体验评分", "产品体验评分", "续航补能评分"]
```

- [ ] **Step 2: Run hierarchy tests to verify they fail**

Run:

```bash
PYTHONPATH=src $HOME/.base-env/bin/pytest tests/test_analysis_hierarchy.py -q
```

Expected: fail because `analysis_hierarchy.py` does not exist.

- [ ] **Step 3: Create hierarchy inference module**

Create `src/nps_platform/inference/analysis_hierarchy.py`:

```python
from __future__ import annotations

from dataclasses import dataclass

from nps_platform.inference.question_rules import QuestionProfile


@dataclass(frozen=True)
class AnalysisMetadata:
    analysis_level: str
    parent_display_name: str | None
    comparable_group: str
    business_domain: str
    survey_path: list[str]


BOARD_SCORE_NAMES = {
    "产品体验评分": "产品体验",
    "销售服务": "销售服务",
    "交付服务": "交付服务",
    "售后服务": "售后服务",
    "品牌形象": "品牌形象",
}

PRODUCT_SUB_DOMAIN_NAMES = {
    "续航补能评分",
    "智能空间评分",
    "辅助驾驶评分",
    "驾驶体验评分",
    "空间舒适评分",
    "健康安全评分",
    "内外饰评分",
    "造型设计评分",
}


def infer_analysis_metadata(profile: QuestionProfile) -> AnalysisMetadata:
    name = profile.display_name
    if name == "总体体验评分":
        return AnalysisMetadata(
            analysis_level="overall",
            parent_display_name=None,
            comparable_group="overall",
            business_domain="总体",
            survey_path=[name],
        )
    if name in BOARD_SCORE_NAMES:
        return AnalysisMetadata(
            analysis_level="board",
            parent_display_name="总体体验评分",
            comparable_group="board_nps_like",
            business_domain=BOARD_SCORE_NAMES[name],
            survey_path=["总体体验评分", name],
        )
    if name in PRODUCT_SUB_DOMAIN_NAMES or profile.module == "产品体验" and profile.is_score:
        return AnalysisMetadata(
            analysis_level="sub_domain",
            parent_display_name="产品体验评分",
            comparable_group="product_sub_domain_nps_like",
            business_domain="产品体验",
            survey_path=["总体体验评分", "产品体验评分", name],
        )
    if profile.is_open_text:
        return AnalysisMetadata(
            analysis_level="text_question",
            parent_display_name=None,
            comparable_group=f"{profile.module}:text",
            business_domain=profile.module,
            survey_path=[profile.module, name],
        )
    return AnalysisMetadata(
        analysis_level="question",
        parent_display_name=None,
        comparable_group=f"{profile.module}:question",
        business_domain=profile.module,
        survey_path=[profile.module, name],
    )
```

- [ ] **Step 4: Extend `QuestionProfile`**

In `src/nps_platform/inference/question_rules.py`, extend the dataclass:

```python
    analysis_level: str = "question"
    parent_display_name: str | None = None
    comparable_group: str | None = None
    business_domain: str | None = None
    survey_path: list[str] | None = None
```

Keep `infer_question_profile` returning these default values for now.

- [ ] **Step 5: Apply hierarchy in survey builder**

In `src/nps_platform/inference/survey_builder.py`, import:

```python
from dataclasses import replace
from nps_platform.inference.analysis_hierarchy import infer_analysis_metadata
```

Replace the current `nodes` list construction with:

```python
    base_nodes = [
        infer_question_profile(column.column_name, column.sample_values)
        for column in sheet.columns
    ]
    nodes = []
    for node in base_nodes:
        metadata = infer_analysis_metadata(node)
        nodes.append(
            replace(
                node,
                analysis_level=metadata.analysis_level,
                parent_display_name=metadata.parent_display_name,
                comparable_group=metadata.comparable_group,
                business_domain=metadata.business_domain,
                survey_path=metadata.survey_path,
            )
        )
```

- [ ] **Step 6: Persist hierarchy metadata**

In `src/nps_platform/initialization.py`, inside `_persist_survey`, after the first node persistence loop and before edges are persisted, set parent links:

```python
    for profile in structure.nodes:
        node = question_by_source[profile.source_column]
        if profile.parent_display_name and profile.parent_display_name in question_by_display:
            node.parent_question_id = question_by_display[profile.parent_display_name].id
        node.analysis_level = profile.analysis_level
        node.comparable_group = profile.comparable_group
        node.business_domain = profile.business_domain
        node.survey_path_json = profile.survey_path or [profile.display_name]
```

Also include these values when constructing `QuestionNode`:

```python
            analysis_level=profile.analysis_level,
            comparable_group=profile.comparable_group,
            business_domain=profile.business_domain,
            survey_path_json=profile.survey_path or [profile.display_name],
```

- [ ] **Step 7: Verify hierarchy**

Run:

```bash
PYTHONPATH=src $HOME/.base-env/bin/pytest tests/test_analysis_hierarchy.py tests/test_survey_builder.py tests/test_initialization.py -q
```

Expected: all selected tests pass.

- [ ] **Step 8: Commit**

```bash
git add src/nps_platform/inference/question_rules.py src/nps_platform/inference/analysis_hierarchy.py src/nps_platform/inference/survey_builder.py src/nps_platform/initialization.py tests/test_analysis_hierarchy.py
git commit -m "feat: infer level-aware NPS analysis hierarchy"
```

---

## Task 4: Add Month Dashboard And Analysis Object APIs

**Files:**
- Modify: `src/nps_platform/schemas/workbench.py`
- Create: `src/nps_platform/services/months.py`
- Create: `src/nps_platform/services/analysis_objects.py`
- Modify: `src/nps_platform/api/routes_workbench.py`
- Create: `tests/test_p0_month_dashboard.py`
- Modify: `tests/test_workbench_api.py`

- [ ] **Step 1: Write failing service tests**

Create `tests/test_p0_month_dashboard.py`:

```python
from nps_platform.config import Settings
from nps_platform.services.analysis_objects import AnalysisObjectService
from nps_platform.services.months import MonthService


def test_month_service_lists_business_months():
    service = MonthService(Settings().database_url)

    months = service.list_months()

    assert months
    assert all(month.period_key for month in months)
    assert all(month.response_count > 0 for month in months)
    assert "90d" not in {month.period_key for month in months}


def test_month_dashboard_contains_overall_and_board_metrics():
    service = MonthService(Settings().database_url)
    period_key = service.list_months()[0].period_key

    dashboard = service.get_dashboard(period_key)

    assert dashboard.period_key == period_key
    assert dashboard.overall is not None
    assert dashboard.overall.metric["n"] > 0
    assert dashboard.board_metrics
    assert all(item.analysis_level == "board" for item in dashboard.board_metrics)


def test_analysis_objects_are_level_aware_and_comparable():
    month_service = MonthService(Settings().database_url)
    period_key = month_service.list_months()[0].period_key
    object_service = AnalysisObjectService(Settings().database_url)

    objects = object_service.list_objects(period_key)

    assert any(item.analysis_level == "overall" for item in objects)
    assert any(item.analysis_level == "board" for item in objects)
    assert all(item.comparable_group for item in objects)
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
PYTHONPATH=src $HOME/.base-env/bin/pytest tests/test_p0_month_dashboard.py -q
```

Expected: fail because `MonthService` and `AnalysisObjectService` do not exist.

- [ ] **Step 3: Add schemas**

Append to `src/nps_platform/schemas/workbench.py`:

```python
class MonthSummary(BaseModel):
    period_key: str
    response_count: int
    survey_version_ids: list[str]
    question_count: int
    data_quality_warnings: list[str]


class AnalysisObjectSummary(BaseModel):
    object_id: str
    question_id: str
    display_name: str
    analysis_level: str
    parent_object_id: str | None = None
    comparable_group: str
    business_domain: str
    survey_path: list[str]
    has_score: bool
    has_choice: bool
    has_text: bool
    reached_count: int
    answered_count: int


class MetricSnapshot(BaseModel):
    object_id: str
    display_name: str
    analysis_level: str
    comparable_group: str
    metric: dict[str, Any]


class MonthDashboardResponse(BaseModel):
    period_key: str
    response_count: int
    overall: MetricSnapshot | None
    board_metrics: list[MetricSnapshot]
    data_quality_warnings: list[str]
```

- [ ] **Step 4: Create `AnalysisObjectService`**

Create `src/nps_platform/services/analysis_objects.py`:

```python
from __future__ import annotations

from sqlalchemy import func, select

from nps_platform.constants import RESPONSE_MONTH_COLUMN
from nps_platform.db import make_session_factory
from nps_platform.models.core import AnswerChoice, AnswerScore, AnswerText, QuestionNode, Response, ResponseNodeState
from nps_platform.schemas.workbench import AnalysisObjectSummary


class AnalysisObjectService:
    def __init__(self, database_url: str):
        self.session_factory = make_session_factory(database_url)

    def list_objects(self, period_key: str) -> list[AnalysisObjectSummary]:
        with self.session_factory() as session:
            response_ids = select(Response.id).where(
                Response.attributes_json.op("->>")(RESPONSE_MONTH_COLUMN) == period_key
            )
            nodes = session.scalars(select(QuestionNode).order_by(QuestionNode.ordinal)).all()
            parent_ids = {
                node.id: node.parent_question_id
                for node in nodes
                if node.parent_question_id
            }
            return [
                self._summary(session, node, response_ids, parent_ids.get(node.id))
                for node in nodes
                if node.analysis_level in {"overall", "board", "sub_domain", "question", "text_question"}
            ]

    def _summary(self, session, node: QuestionNode, response_ids, parent_id: str | None) -> AnalysisObjectSummary:
        score_count = session.scalar(
            select(func.count(AnswerScore.id)).where(
                AnswerScore.question_node_id == node.id,
                AnswerScore.response_id.in_(response_ids),
            )
        ) or 0
        choice_count = session.scalar(
            select(func.count(AnswerChoice.id)).where(
                AnswerChoice.question_node_id == node.id,
                AnswerChoice.response_id.in_(response_ids),
            )
        ) or 0
        text_count = session.scalar(
            select(func.count(AnswerText.id)).where(
                AnswerText.question_node_id == node.id,
                AnswerText.response_id.in_(response_ids),
            )
        ) or 0
        state_rows = session.execute(
            select(ResponseNodeState.state, func.count(ResponseNodeState.id))
            .where(
                ResponseNodeState.question_node_id == node.id,
                ResponseNodeState.response_id.in_(response_ids),
            )
            .group_by(ResponseNodeState.state)
        ).all()
        state_counts = {state: count for state, count in state_rows}
        return AnalysisObjectSummary(
            object_id=node.id,
            question_id=node.id,
            display_name=node.display_name,
            analysis_level=node.analysis_level,
            parent_object_id=parent_id,
            comparable_group=node.comparable_group or f"{node.module}:question",
            business_domain=node.business_domain or node.module,
            survey_path=node.survey_path_json or [node.display_name],
            has_score=score_count > 0,
            has_choice=choice_count > 0,
            has_text=text_count > 0,
            reached_count=sum(state_counts.values()),
            answered_count=state_counts.get("answered", 0),
        )
```

- [ ] **Step 5: Create `MonthService`**

Create `src/nps_platform/services/months.py`:

```python
from __future__ import annotations

from sqlalchemy import func, select

from nps_platform.analysis.metrics import score_metrics
from nps_platform.constants import RESPONSE_MONTH_COLUMN
from nps_platform.db import make_session_factory
from nps_platform.models.core import AnswerScore, QuestionNode, Response
from nps_platform.schemas.workbench import MetricSnapshot, MonthDashboardResponse, MonthSummary
from nps_platform.services.analysis_objects import AnalysisObjectService


class MonthService:
    def __init__(self, database_url: str):
        self.database_url = database_url
        self.session_factory = make_session_factory(database_url)

    def list_months(self) -> list[MonthSummary]:
        with self.session_factory() as session:
            month_expr = Response.attributes_json.op("->>")(RESPONSE_MONTH_COLUMN)
            rows = session.execute(
                select(month_expr.label("period_key"), func.count(Response.id))
                .where(month_expr.is_not(None), month_expr != "")
                .group_by(month_expr)
                .order_by(month_expr)
            ).all()
            summaries = []
            for period_key, response_count in rows:
                survey_version_ids = session.scalars(
                    select(Response.survey_version_id)
                    .where(month_expr == period_key)
                    .distinct()
                ).all()
                question_count = session.scalar(select(func.count(QuestionNode.id))) or 0
                summaries.append(
                    MonthSummary(
                        period_key=period_key,
                        response_count=response_count,
                        survey_version_ids=list(survey_version_ids),
                        question_count=question_count,
                        data_quality_warnings=[],
                    )
                )
            return summaries

    def get_dashboard(self, period_key: str) -> MonthDashboardResponse:
        object_service = AnalysisObjectService(self.database_url)
        objects = object_service.list_objects(period_key)
        overall = next((item for item in objects if item.analysis_level == "overall" and item.has_score), None)
        boards = [item for item in objects if item.analysis_level == "board" and item.has_score]
        with self.session_factory() as session:
            overall_metric = self._metric_for(session, period_key, overall) if overall else None
            board_metrics = [self._metric_for(session, period_key, item) for item in boards]
        month = next((item for item in self.list_months() if item.period_key == period_key), None)
        if month is None:
            raise ValueError(f"Unknown period_key: {period_key}")
        return MonthDashboardResponse(
            period_key=period_key,
            response_count=month.response_count,
            overall=overall_metric,
            board_metrics=board_metrics,
            data_quality_warnings=month.data_quality_warnings,
        )

    def _metric_for(self, session, period_key: str, item) -> MetricSnapshot:
        response_ids = select(Response.id).where(
            Response.attributes_json.op("->>")(RESPONSE_MONTH_COLUMN) == period_key
        )
        scores = session.scalars(
            select(AnswerScore.score_value).where(
                AnswerScore.question_node_id == item.question_id,
                AnswerScore.response_id.in_(response_ids),
            )
        ).all()
        return MetricSnapshot(
            object_id=item.object_id,
            display_name=item.display_name,
            analysis_level=item.analysis_level,
            comparable_group=item.comparable_group,
            metric=score_metrics(scores),
        )
```

- [ ] **Step 6: Add API routes**

In `src/nps_platform/api/routes_workbench.py`, import new schemas and services:

```python
from nps_platform.schemas.workbench import AnalysisObjectSummary, MonthDashboardResponse, MonthSummary
from nps_platform.services.analysis_objects import AnalysisObjectService
from nps_platform.services.months import MonthService
```

Add route helpers:

```python
def month_service() -> MonthService:
    return MonthService(Settings().database_url)


def analysis_object_service() -> AnalysisObjectService:
    return AnalysisObjectService(Settings().database_url)
```

Add endpoints:

```python
@router.get("/months", response_model=list[MonthSummary])
def list_months() -> list[MonthSummary]:
    return month_service().list_months()


@router.get("/months/{period_key}/dashboard", response_model=MonthDashboardResponse)
def get_month_dashboard(period_key: str) -> MonthDashboardResponse:
    try:
        return month_service().get_dashboard(period_key)
    except ValueError as exc:
        raise not_found(exc) from exc


@router.get("/months/{period_key}/analysis-objects", response_model=list[AnalysisObjectSummary])
def list_analysis_objects(period_key: str) -> list[AnalysisObjectSummary]:
    return analysis_object_service().list_objects(period_key)
```

- [ ] **Step 7: Verify service and API tests**

Run:

```bash
PYTHONPATH=src $HOME/.base-env/bin/pytest tests/test_p0_month_dashboard.py tests/test_workbench_api.py -q
```

Expected: all selected tests pass.

- [ ] **Step 8: Commit**

```bash
git add src/nps_platform/schemas/workbench.py src/nps_platform/services/months.py src/nps_platform/services/analysis_objects.py src/nps_platform/api/routes_workbench.py tests/test_p0_month_dashboard.py tests/test_workbench_api.py
git commit -m "feat: expose month dashboard analysis objects"
```

---

## Task 5: Add Survey Context And Raw Answer Browser APIs

**Files:**
- Modify: `src/nps_platform/schemas/workbench.py`
- Create: `src/nps_platform/services/survey_context.py`
- Create: `src/nps_platform/services/raw_answers.py`
- Modify: `src/nps_platform/api/routes_workbench.py`
- Create: `tests/test_survey_context.py`
- Create: `tests/test_raw_answers.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_survey_context.py`:

```python
from nps_platform.config import Settings
from nps_platform.services.months import MonthService
from nps_platform.services.survey_context import SurveyContextService


def test_survey_context_has_original_view_and_path_graph():
    period_key = MonthService(Settings().database_url).list_months()[0].period_key
    service = SurveyContextService(Settings().database_url)

    context = service.get_context(period_key)

    assert context.period_key == period_key
    assert context.original_sections
    assert context.graph.nodes
    assert context.graph.edges
    assert isinstance(context.change_history, list)
```

Create `tests/test_raw_answers.py`:

```python
from nps_platform.config import Settings
from nps_platform.services.months import MonthService
from nps_platform.services.raw_answers import RawAnswerService


def test_raw_answer_service_returns_readable_long_table():
    period_key = MonthService(Settings().database_url).list_months()[0].period_key
    service = RawAnswerService(Settings().database_url)

    result = service.list_answers(period_key=period_key, limit=25)

    assert result.period_key == period_key
    assert result.rows
    first = result.rows[0]
    assert first.period_key == period_key
    assert first.question_text
    assert first.answer_kind in {"score", "choice", "open_text", "attribute", "state"}
    assert first.excel_row_index is None
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
PYTHONPATH=src $HOME/.base-env/bin/pytest tests/test_survey_context.py tests/test_raw_answers.py -q
```

Expected: fail because services and schemas do not exist.

- [ ] **Step 3: Add schemas**

Append to `src/nps_platform/schemas/workbench.py`:

```python
class SurveyOriginalQuestion(BaseModel):
    question_id: str
    display_name: str
    question_type: str
    options: list[str]
    survey_path: list[str]
    reached_count: int


class SurveyOriginalSection(BaseModel):
    section_key: str
    display_name: str
    questions: list[SurveyOriginalQuestion]


class SurveyGraphNode(BaseModel):
    id: str
    label: str
    analysis_level: str
    business_domain: str


class SurveyGraphEdge(BaseModel):
    source: str
    target: str
    label: str
    condition: dict[str, Any]


class SurveyGraph(BaseModel):
    nodes: list[SurveyGraphNode]
    edges: list[SurveyGraphEdge]


class SurveyChangeRecord(BaseModel):
    change_type: str
    source_question_id: str | None = None
    target_question_id: str | None = None
    summary: str
    confidence: float


class SurveyContextResponse(BaseModel):
    period_key: str
    original_sections: list[SurveyOriginalSection]
    graph: SurveyGraph
    change_history: list[SurveyChangeRecord]


class RawAnswerRow(BaseModel):
    response_id: str
    source_id: str | None = None
    period_key: str
    survey_version_id: str
    business_domain: str
    survey_path: list[str]
    question_id: str
    question_text: str
    answer_kind: str
    answer_value: str | float | None = None
    option_label: str | None = None
    text_value: str | None = None
    node_state: str
    excel_row_index: int | None = None
    excel_column_name: str | None = None


class RawAnswerPage(BaseModel):
    period_key: str
    total: int
    limit: int
    offset: int
    rows: list[RawAnswerRow]
```

- [ ] **Step 4: Create survey context service**

Create `src/nps_platform/services/survey_context.py`:

```python
from __future__ import annotations

from collections import defaultdict

from sqlalchemy import func, select

from nps_platform.api.db_readers import branch_condition_label
from nps_platform.constants import RESPONSE_MONTH_COLUMN
from nps_platform.db import make_session_factory
from nps_platform.models.core import QuestionEdge, QuestionNode, QuestionOption, Response, ResponseNodeState, SurveyQuestionLink
from nps_platform.schemas.workbench import (
    SurveyChangeRecord,
    SurveyContextResponse,
    SurveyGraph,
    SurveyGraphEdge,
    SurveyGraphNode,
    SurveyOriginalQuestion,
    SurveyOriginalSection,
)


class SurveyContextService:
    def __init__(self, database_url: str):
        self.session_factory = make_session_factory(database_url)

    def get_context(self, period_key: str) -> SurveyContextResponse:
        with self.session_factory() as session:
            response_ids = select(Response.id).where(
                Response.attributes_json.op("->>")(RESPONSE_MONTH_COLUMN) == period_key
            )
            survey_version_ids = session.scalars(
                select(Response.survey_version_id).where(Response.id.in_(response_ids)).distinct()
            ).all()
            nodes = session.scalars(
                select(QuestionNode)
                .where(QuestionNode.survey_version_id.in_(survey_version_ids))
                .order_by(QuestionNode.ordinal)
            ).all()
            options = session.execute(
                select(QuestionOption.question_node_id, QuestionOption.option_label)
                .where(QuestionOption.question_node_id.in_([node.id for node in nodes]))
                .order_by(QuestionOption.ordinal)
            ).all()
            options_by_node: dict[str, list[str]] = defaultdict(list)
            for question_id, label in options:
                options_by_node[question_id].append(label)
            reached_counts = {
                question_id: count
                for question_id, count in session.execute(
                    select(ResponseNodeState.question_node_id, func.count(ResponseNodeState.id))
                    .where(ResponseNodeState.response_id.in_(response_ids))
                    .group_by(ResponseNodeState.question_node_id)
                ).all()
            }
            section_map: dict[str, list[SurveyOriginalQuestion]] = defaultdict(list)
            for node in nodes:
                section_map[node.module].append(
                    SurveyOriginalQuestion(
                        question_id=node.id,
                        display_name=node.display_name,
                        question_type=node.question_type,
                        options=options_by_node.get(node.id, []),
                        survey_path=node.survey_path_json or [node.display_name],
                        reached_count=reached_counts.get(node.id, 0),
                    )
                )
            edges = session.scalars(
                select(QuestionEdge).where(QuestionEdge.survey_version_id.in_(survey_version_ids))
            ).all()
            links = session.scalars(select(SurveyQuestionLink)).all()
            change_history = [
                SurveyChangeRecord(
                    change_type=link.link_type,
                    source_question_id=link.source_question_id,
                    target_question_id=link.target_question_id,
                    summary=link.evidence_json.get("summary", link.link_type),
                    confidence=link.confidence,
                )
                for link in links
            ]
        return SurveyContextResponse(
            period_key=period_key,
            original_sections=[
                SurveyOriginalSection(section_key=key, display_name=key, questions=value)
                for key, value in section_map.items()
            ],
            graph=SurveyGraph(
                nodes=[
                    SurveyGraphNode(
                        id=node.id,
                        label=node.display_name,
                        analysis_level=node.analysis_level,
                        business_domain=node.business_domain or node.module,
                    )
                    for node in nodes
                ],
                edges=[
                    SurveyGraphEdge(
                        source=edge.source_question_id,
                        target=edge.target_question_id,
                        label=branch_condition_label(edge.condition_json),
                        condition=edge.condition_json,
                    )
                    for edge in edges
                ],
            ),
            change_history=change_history,
        )
```

- [ ] **Step 5: Create raw answer service**

Create `src/nps_platform/services/raw_answers.py`:

```python
from __future__ import annotations

from sqlalchemy import func, select

from nps_platform.constants import RESPONSE_MONTH_COLUMN
from nps_platform.db import make_session_factory
from nps_platform.models.core import AnswerChoice, AnswerScore, AnswerText, QuestionNode, Response, ResponseNodeState
from nps_platform.schemas.workbench import RawAnswerPage, RawAnswerRow


class RawAnswerService:
    def __init__(self, database_url: str):
        self.session_factory = make_session_factory(database_url)

    def list_answers(
        self,
        *,
        period_key: str,
        question_id: str | None = None,
        limit: int = 100,
        offset: int = 0,
        include_audit: bool = False,
    ) -> RawAnswerPage:
        with self.session_factory() as session:
            response_query = select(Response).where(
                Response.attributes_json.op("->>")(RESPONSE_MONTH_COLUMN) == period_key
            )
            responses = session.scalars(response_query.order_by(Response.source_id).limit(limit).offset(offset)).all()
            total = session.scalar(
                select(func.count(Response.id)).where(
                    Response.attributes_json.op("->>")(RESPONSE_MONTH_COLUMN) == period_key
                )
            ) or 0
            node_query = select(QuestionNode).order_by(QuestionNode.ordinal)
            if question_id:
                node_query = node_query.where(QuestionNode.id == question_id)
            nodes = session.scalars(node_query).all()
            node_by_id = {node.id: node for node in nodes}
            rows: list[RawAnswerRow] = []
            for response in responses:
                state_rows = session.scalars(
                    select(ResponseNodeState).where(
                        ResponseNodeState.response_id == response.id,
                        ResponseNodeState.question_node_id.in_(node_by_id.keys()),
                    )
                ).all()
                state_by_question = {state.question_node_id: state.state for state in state_rows}
                score_by_question = {
                    item.question_node_id: item.score_value
                    for item in session.scalars(
                        select(AnswerScore).where(
                            AnswerScore.response_id == response.id,
                            AnswerScore.question_node_id.in_(node_by_id.keys()),
                        )
                    ).all()
                }
                text_by_question = {
                    item.question_node_id: item.text_value
                    for item in session.scalars(
                        select(AnswerText).where(
                            AnswerText.response_id == response.id,
                            AnswerText.question_node_id.in_(node_by_id.keys()),
                        )
                    ).all()
                }
                choice_rows = session.scalars(
                    select(AnswerChoice).where(
                        AnswerChoice.response_id == response.id,
                        AnswerChoice.question_node_id.in_(node_by_id.keys()),
                    )
                ).all()
                choice_by_question: dict[str, list[AnswerChoice]] = {}
                for choice in choice_rows:
                    choice_by_question.setdefault(choice.question_node_id, []).append(choice)
                for node in nodes:
                    state = state_by_question.get(node.id, "not_reached")
                    if node.id in score_by_question:
                        rows.append(self._row(response, period_key, node, "score", state, score_by_question[node.id], None, None, include_audit))
                    elif node.id in text_by_question:
                        rows.append(self._row(response, period_key, node, "open_text", state, None, None, text_by_question[node.id], include_audit))
                    elif node.id in choice_by_question:
                        for choice in choice_by_question[node.id]:
                            rows.append(self._row(response, period_key, node, "choice", state, choice.option_value, choice.option_value, None, include_audit))
                    else:
                        rows.append(self._row(response, period_key, node, "state", state, None, None, None, include_audit))
        return RawAnswerPage(period_key=period_key, total=total, limit=limit, offset=offset, rows=rows)

    def _row(self, response, period_key: str, node: QuestionNode, answer_kind: str, state: str, value, option_label, text_value, include_audit: bool) -> RawAnswerRow:
        return RawAnswerRow(
            response_id=response.id,
            source_id=response.source_id,
            period_key=period_key,
            survey_version_id=response.survey_version_id,
            business_domain=node.business_domain or node.module,
            survey_path=node.survey_path_json or [node.display_name],
            question_id=node.id,
            question_text=node.display_name,
            answer_kind=answer_kind,
            answer_value=value,
            option_label=option_label,
            text_value=text_value,
            node_state=state,
            excel_row_index=None,
            excel_column_name=node.source_column if include_audit else None,
        )
```

- [ ] **Step 6: Add API routes**

In `src/nps_platform/api/routes_workbench.py`, import schemas and services:

```python
from nps_platform.schemas.workbench import RawAnswerPage, SurveyContextResponse
from nps_platform.services.raw_answers import RawAnswerService
from nps_platform.services.survey_context import SurveyContextService
```

Add endpoints:

```python
@router.get("/months/{period_key}/survey-context", response_model=SurveyContextResponse)
def get_survey_context(period_key: str) -> SurveyContextResponse:
    return SurveyContextService(Settings().database_url).get_context(period_key)


@router.get("/months/{period_key}/raw-answers", response_model=RawAnswerPage)
def list_raw_answers(
    period_key: str,
    question_id: str | None = None,
    limit: int = 100,
    offset: int = 0,
    include_audit: bool = False,
) -> RawAnswerPage:
    return RawAnswerService(Settings().database_url).list_answers(
        period_key=period_key,
        question_id=question_id,
        limit=limit,
        offset=offset,
        include_audit=include_audit,
    )
```

- [ ] **Step 7: Verify APIs**

Run:

```bash
PYTHONPATH=src $HOME/.base-env/bin/pytest tests/test_survey_context.py tests/test_raw_answers.py tests/test_workbench_api.py -q
```

Expected: all selected tests pass.

- [ ] **Step 8: Commit**

```bash
git add src/nps_platform/schemas/workbench.py src/nps_platform/services/survey_context.py src/nps_platform/services/raw_answers.py src/nps_platform/api/routes_workbench.py tests/test_survey_context.py tests/test_raw_answers.py tests/test_workbench_api.py
git commit -m "feat: expose survey context raw answer browser"
```

---

## Task 6: Add Traditional Driver Suite, Subjective LLM Unit, And Harness Trace Service

**Files:**
- Create: `src/nps_platform/analysis/driver_suite.py`
- Create: `src/nps_platform/llm/subjective_pipeline.py`
- Create: `src/nps_platform/services/model_runs.py`
- Modify: `src/nps_platform/schemas/workbench.py`
- Modify: `src/nps_platform/api/routes_workbench.py`
- Create: `tests/test_driver_suite.py`
- Create: `tests/test_subjective_pipeline.py`

- [ ] **Step 1: Write failing driver suite tests**

Create `tests/test_driver_suite.py`:

```python
import numpy as np

from nps_platform.analysis.driver_suite import run_driver_suite


def test_driver_suite_outputs_correlation_and_stability_records():
    target = np.array([10, 9, 8, 6, 5, 9], dtype=float)
    features = {
        "产品体验": np.array([10, 9, 8, 5, 6, 9], dtype=float),
        "售后服务": np.array([8, 8, 7, 6, 5, 8], dtype=float),
    }

    result = run_driver_suite(target=target, features=features, bootstrap_rounds=20, random_seed=7)

    assert result["n"] == 6
    assert {item["feature"] for item in result["correlations"]} == {"产品体验", "售后服务"}
    assert all("pearson" in item for item in result["correlations"])
    assert all("spearman" in item for item in result["correlations"])
    assert result["model"]["r2"] is not None
    assert result["stability"]
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
PYTHONPATH=src $HOME/.base-env/bin/pytest tests/test_driver_suite.py -q
```

Expected: fail because `driver_suite.py` does not exist.

- [ ] **Step 3: Create driver suite**

Create `src/nps_platform/analysis/driver_suite.py`:

```python
from __future__ import annotations

from typing import Any

import numpy as np
from scipy.stats import pearsonr, spearmanr
from sklearn.linear_model import Ridge
from sklearn.metrics import r2_score


def _clean_matrix(target, features: dict[str, Any]):
    y = np.asarray(target, dtype=float)
    names = list(features.keys())
    x = np.column_stack([np.asarray(features[name], dtype=float) for name in names])
    mask = np.isfinite(y) & np.all(np.isfinite(x), axis=1)
    return y[mask], x[mask], names


def _safe_corr(fn, x, y) -> float | None:
    if len(x) < 3 or len(set(x.tolist())) < 2 or len(set(y.tolist())) < 2:
        return None
    value = fn(x, y).statistic
    return None if np.isnan(value) else float(value)


def run_driver_suite(
    *,
    target,
    features: dict[str, Any],
    bootstrap_rounds: int = 100,
    random_seed: int = 42,
) -> dict[str, Any]:
    y, x, names = _clean_matrix(target, features)
    correlations = [
        {
            "feature": name,
            "pearson": _safe_corr(pearsonr, x[:, index], y),
            "spearman": _safe_corr(spearmanr, x[:, index], y),
        }
        for index, name in enumerate(names)
    ]
    if len(y) < 3 or not names:
        return {"n": int(len(y)), "correlations": correlations, "model": {"r2": None, "coefficients": []}, "stability": []}

    model = Ridge(alpha=1.0)
    model.fit(x, y)
    prediction = model.predict(x)
    coefficients = [
        {"feature": name, "coefficient": float(model.coef_[index])}
        for index, name in enumerate(names)
    ]
    rng = np.random.default_rng(random_seed)
    stability_counts = {name: 0 for name in names}
    for _ in range(bootstrap_rounds):
        indices = rng.integers(0, len(y), size=len(y))
        sample_x = x[indices]
        sample_y = y[indices]
        sample_model = Ridge(alpha=1.0).fit(sample_x, sample_y)
        top_index = int(np.argmax(np.abs(sample_model.coef_)))
        stability_counts[names[top_index]] += 1
    return {
        "n": int(len(y)),
        "correlations": correlations,
        "model": {
            "r2": float(r2_score(y, prediction)),
            "coefficients": coefficients,
        },
        "stability": [
            {"feature": name, "top_driver_rate": stability_counts[name] / bootstrap_rounds}
            for name in names
        ],
    }
```

- [ ] **Step 4: Write failing subjective LLM unit tests**

Create `tests/test_subjective_pipeline.py`:

```python
from nps_platform.llm.subjective_pipeline import build_subjective_unit, parse_subjective_output


def test_subjective_unit_uses_one_month_one_question_context():
    unit = build_subjective_unit(
        period_key="2026-04",
        question_id="q-endurance-text",
        question_name="续航补能不满意原因",
        upstream_context={"score_question": "续航补能评分", "score_filter": "0-8"},
        texts=["高速能耗偏高", "充电速度慢"],
        max_samples=10,
    )

    assert unit["unit_key"] == "2026-04:q-endurance-text"
    assert unit["period_key"] == "2026-04"
    assert unit["question_id"] == "q-endurance-text"
    assert unit["upstream_context"]["score_filter"] == "0-8"
    assert unit["texts"] == ["高速能耗偏高", "充电速度慢"]


def test_parse_subjective_output_normalizes_required_fields():
    parsed = parse_subjective_output(
        {
            "items": [
                {
                    "theme": "能耗偏高",
                    "subtheme": "高速能耗",
                    "sentiment": "negative",
                    "severity": "high",
                    "evidence_text": "高速能耗偏高",
                    "confidence": 0.82,
                }
            ]
        }
    )

    assert parsed["items"][0]["theme"] == "能耗偏高"
    assert parsed["items"][0]["severity"] == "high"
    assert parsed["items"][0]["needs_review"] is False
```

- [ ] **Step 5: Run subjective tests to verify they fail**

Run:

```bash
PYTHONPATH=src $HOME/.base-env/bin/pytest tests/test_subjective_pipeline.py -q
```

Expected: fail because `subjective_pipeline.py` does not exist.

- [ ] **Step 6: Create subjective pipeline helpers**

Create `src/nps_platform/llm/subjective_pipeline.py`:

```python
from __future__ import annotations

from typing import Any


REQUIRED_FIELDS = {
    "theme",
    "subtheme",
    "sentiment",
    "severity",
    "evidence_text",
    "confidence",
}


def build_subjective_unit(
    *,
    period_key: str,
    question_id: str,
    question_name: str,
    upstream_context: dict[str, Any],
    texts: list[str],
    max_samples: int = 200,
) -> dict[str, Any]:
    clean_texts = [text.strip() for text in texts if text and text.strip()]
    return {
        "unit_key": f"{period_key}:{question_id}",
        "period_key": period_key,
        "question_id": question_id,
        "question_name": question_name,
        "upstream_context": upstream_context,
        "texts": clean_texts[:max_samples],
        "input_policy": {
            "principle": "one_month_one_open_question",
            "max_samples": max_samples,
        },
    }


def parse_subjective_output(raw_output: dict[str, Any]) -> dict[str, Any]:
    items = raw_output.get("items", [])
    normalized = []
    for item in items:
        missing = REQUIRED_FIELDS - set(item.keys())
        confidence = float(item.get("confidence") or 0)
        normalized.append(
            {
                "theme": str(item.get("theme", "")).strip(),
                "subtheme": str(item.get("subtheme", "")).strip(),
                "sentiment": str(item.get("sentiment", "neutral")).strip(),
                "severity": str(item.get("severity", "medium")).strip(),
                "evidence_text": str(item.get("evidence_text", "")).strip(),
                "confidence": confidence,
                "needs_review": bool(missing) or confidence < 0.6,
                "missing_fields": sorted(missing),
            }
        )
    return {"items": normalized, "item_count": len(normalized)}
```

- [ ] **Step 7: Add Harness schemas**

Append to `src/nps_platform/schemas/workbench.py`:

```python
class ModelRunSummary(BaseModel):
    run_id: str
    node_key: str
    status: str
    payload: dict[str, Any]


class HarnessTraceDetail(BaseModel):
    run_id: str | None = None
    task_id: str | None = None
    tool_key: str
    model_provider: str | None = None
    model_name: str | None = None
    prompt_template: str | None = None
    input_scope: dict[str, Any]
    raw_input: dict[str, Any] | None = None
    raw_output: dict[str, Any] | None = None
    parsed_output: dict[str, Any] | None = None
    transparent_fields: list[str]
    can_rerun: bool
```

- [ ] **Step 8: Create model run service**

Create `src/nps_platform/services/model_runs.py`:

```python
from __future__ import annotations

from sqlalchemy import select

from nps_platform.db import make_session_factory
from nps_platform.models.ai import LlmRawOutput, LlmTask, ModelRegistry, PipelineNodeRun, PromptTemplate
from nps_platform.schemas.workbench import HarnessTraceDetail


class ModelRunService:
    def __init__(self, database_url: str):
        self.session_factory = make_session_factory(database_url)

    def get_harness_trace(self, task_id: str) -> HarnessTraceDetail:
        with self.session_factory() as session:
            task = session.get(LlmTask, task_id)
            if task is None:
                raise ValueError(f"Unknown LLM task: {task_id}")
            model = session.get(ModelRegistry, task.model_id) if task.model_id else None
            prompt = session.get(PromptTemplate, task.prompt_template_id) if task.prompt_template_id else None
            node_run = session.get(PipelineNodeRun, task.pipeline_node_run_id) if task.pipeline_node_run_id else None
            raw = session.scalar(select(LlmRawOutput).where(LlmRawOutput.llm_task_id == task.id))
        return HarnessTraceDetail(
            run_id=node_run.pipeline_run_id if node_run else None,
            task_id=task.id,
            tool_key=node_run.node_key if node_run else task.task_key,
            model_provider=model.provider if model else None,
            model_name=model.model_name if model else None,
            prompt_template=prompt.template_text if prompt else None,
            input_scope=task.input_scope_json,
            raw_input=raw.raw_input_json if raw else None,
            raw_output=raw.raw_output_json if raw else None,
            parsed_output=raw.raw_output_json if raw else None,
            transparent_fields=[
                "input_scope",
                "prompt_template",
                "model_provider",
                "model_name",
                "max_concurrency",
                "batch_size",
                "raw_input",
                "raw_output",
                "parsed_output",
            ],
            can_rerun=True,
        )
```

- [ ] **Step 9: Add Harness endpoint**

In `src/nps_platform/api/routes_workbench.py`, import:

```python
from nps_platform.schemas.workbench import HarnessTraceDetail
from nps_platform.services.model_runs import ModelRunService
```

Add endpoint:

```python
@router.get("/harness/llm-tasks/{task_id}", response_model=HarnessTraceDetail)
def get_llm_harness_trace(task_id: str) -> HarnessTraceDetail:
    try:
        return ModelRunService(Settings().database_url).get_harness_trace(task_id)
    except ValueError as exc:
        raise not_found(exc) from exc
```

- [ ] **Step 10: Verify driver, subjective pipeline, and Harness tests**

Run:

```bash
PYTHONPATH=src $HOME/.base-env/bin/pytest tests/test_driver_suite.py tests/test_subjective_pipeline.py tests/test_llm_harness.py tests/test_workbench_api.py -q
```

Expected: all selected tests pass.

- [ ] **Step 11: Commit**

```bash
git add src/nps_platform/analysis/driver_suite.py src/nps_platform/llm/subjective_pipeline.py src/nps_platform/services/model_runs.py src/nps_platform/schemas/workbench.py src/nps_platform/api/routes_workbench.py tests/test_driver_suite.py tests/test_subjective_pipeline.py
git commit -m "feat: add driver suite and harness traces"
```

---

## Task 7: Add Frontend Data Contracts And Prism-Grade Dependencies

**Files:**
- Modify: `frontend/package.json`
- Modify: `frontend/package-lock.json`
- Modify: `frontend/src/types/workbench.ts`
- Modify: `frontend/src/api.ts`

- [ ] **Step 1: Install chart and grid dependencies**

Run:

```bash
cd frontend
npm install echarts echarts-for-react ag-grid-community ag-grid-react --cache /tmp/nps_npm_cache
```

Expected: `frontend/package.json` and `frontend/package-lock.json` include `echarts`, `echarts-for-react`, `ag-grid-community`, and `ag-grid-react`.

- [ ] **Step 2: Add frontend P0 types**

Append to `frontend/src/types/workbench.ts`:

```ts
export type MonthSummary = {
  period_key: string;
  response_count: number;
  survey_version_ids: string[];
  question_count: number;
  data_quality_warnings: string[];
};

export type AnalysisObjectSummary = {
  object_id: string;
  question_id: string;
  display_name: string;
  analysis_level: string;
  parent_object_id?: string | null;
  comparable_group: string;
  business_domain: string;
  survey_path: string[];
  has_score: boolean;
  has_choice: boolean;
  has_text: boolean;
  reached_count: number;
  answered_count: number;
};

export type MetricSnapshot = {
  object_id: string;
  display_name: string;
  analysis_level: string;
  comparable_group: string;
  metric: {
    n: number;
    mean?: number | null;
    promoter_count?: number;
    passive_count?: number;
    detractor_count?: number;
    nps_like?: number | null;
    low_rate_0_8?: number | null;
    [key: string]: unknown;
  };
};

export type MonthDashboardResponse = {
  period_key: string;
  response_count: number;
  overall: MetricSnapshot | null;
  board_metrics: MetricSnapshot[];
  data_quality_warnings: string[];
};

export type SurveyContextResponse = {
  period_key: string;
  original_sections: Array<{
    section_key: string;
    display_name: string;
    questions: Array<{
      question_id: string;
      display_name: string;
      question_type: string;
      options: string[];
      survey_path: string[];
      reached_count: number;
    }>;
  }>;
  graph: {
    nodes: Array<{ id: string; label: string; analysis_level: string; business_domain: string }>;
    edges: Array<{ source: string; target: string; label: string; condition: Record<string, unknown> }>;
  };
  change_history: Array<{
    change_type: string;
    source_question_id?: string | null;
    target_question_id?: string | null;
    summary: string;
    confidence: number;
  }>;
};

export type RawAnswerPage = {
  period_key: string;
  total: number;
  limit: number;
  offset: number;
  rows: Array<{
    response_id: string;
    source_id?: string | null;
    period_key: string;
    survey_version_id: string;
    business_domain: string;
    survey_path: string[];
    question_id: string;
    question_text: string;
    answer_kind: string;
    answer_value?: string | number | null;
    option_label?: string | null;
    text_value?: string | null;
    node_state: string;
    excel_row_index?: number | null;
    excel_column_name?: string | null;
  }>;
};
```

- [ ] **Step 3: Add API fetchers**

In `frontend/src/api.ts`, extend imports:

```ts
  AnalysisObjectSummary,
  MonthDashboardResponse,
  MonthSummary,
  RawAnswerPage,
  SurveyContextResponse,
```

Add fetchers:

```ts
export function fetchMonths() {
  return fetchJson<MonthSummary[]>("/api/months", "Failed to fetch months");
}

export function fetchMonthDashboard(periodKey: string) {
  return fetchJson<MonthDashboardResponse>(
    `/api/months/${encodeURIComponent(periodKey)}/dashboard`,
    "Failed to fetch month dashboard",
  );
}

export function fetchAnalysisObjects(periodKey: string) {
  return fetchJson<AnalysisObjectSummary[]>(
    `/api/months/${encodeURIComponent(periodKey)}/analysis-objects`,
    "Failed to fetch analysis objects",
  );
}

export function fetchSurveyContext(periodKey: string) {
  return fetchJson<SurveyContextResponse>(
    `/api/months/${encodeURIComponent(periodKey)}/survey-context`,
    "Failed to fetch survey context",
  );
}

export function fetchRawAnswers(periodKey: string, params?: { questionId?: string; limit?: number; offset?: number }) {
  const search = new URLSearchParams();
  if (params?.questionId) search.set("question_id", params.questionId);
  if (params?.limit) search.set("limit", String(params.limit));
  if (params?.offset) search.set("offset", String(params.offset));
  const suffix = search.toString() ? `?${search.toString()}` : "";
  return fetchJson<RawAnswerPage>(
    `/api/months/${encodeURIComponent(periodKey)}/raw-answers${suffix}`,
    "Failed to fetch raw answers",
  );
}
```

- [ ] **Step 4: Verify TypeScript build**

Run:

```bash
cd frontend
npm run build
```

Expected: build passes.

- [ ] **Step 5: Commit**

```bash
git add frontend/package.json frontend/package-lock.json frontend/src/types/workbench.ts frontend/src/api.ts
git commit -m "feat: add frontend P0 API contracts"
```

---

## Task 8: Build Chart, Grid, Tabs, And Drawer Primitives

**Files:**
- Create: `frontend/src/components/charts/chartTypes.ts`
- Create: `frontend/src/components/charts/UniversalChart.tsx`
- Create: `frontend/src/components/grid/AnalyticsGrid.tsx`
- Create: `frontend/src/components/ui/Tabs.tsx`
- Create: `frontend/src/components/ui/Drawer.tsx`
- Modify: `frontend/src/styles.css`

- [ ] **Step 1: Create chart types**

Create `frontend/src/components/charts/chartTypes.ts`:

```ts
export type ChartType = "bar" | "line" | "area";

export type ChartSeries = {
  name: string;
  data: number[];
  color?: string;
};

export type ChartBucket = {
  label: string;
  rangeLabel?: string;
};
```

- [ ] **Step 2: Create ECharts wrapper**

Create `frontend/src/components/charts/UniversalChart.tsx`:

```tsx
import ReactECharts from "echarts-for-react";
import type { ChartBucket, ChartSeries, ChartType } from "./chartTypes";

type UniversalChartProps = {
  buckets: ChartBucket[];
  series: ChartSeries[];
  chartType?: ChartType;
  height?: number;
};

export function UniversalChart({
  buckets,
  series,
  chartType = "bar",
  height = 320,
}: UniversalChartProps) {
  const labels = buckets.map((bucket) => bucket.label);
  const option = {
    tooltip: { trigger: "axis", confine: true },
    legend: { bottom: 0, type: "scroll" },
    grid: { left: 36, right: 20, top: 28, bottom: 54, containLabel: true },
    xAxis: { type: "category", data: labels, axisLabel: { hideOverlap: true } },
    yAxis: { type: "value" },
    toolbox: {
      right: 8,
      feature: {
        saveAsImage: { title: "导出图片", type: "png", backgroundColor: "#ffffff", pixelRatio: 2 },
      },
    },
    series: series.map((item) => ({
      name: item.name,
      type: chartType === "area" ? "line" : chartType,
      data: item.data,
      smooth: chartType !== "bar",
      areaStyle: chartType === "area" ? { opacity: 0.22 } : undefined,
      itemStyle: item.color ? { color: item.color } : undefined,
      barMaxWidth: 44,
    })),
  };

  return <ReactECharts option={option} style={{ height, width: "100%" }} notMerge />;
}
```

- [ ] **Step 3: Create AG Grid wrapper**

Create `frontend/src/components/grid/AnalyticsGrid.tsx`:

```tsx
import { AgGridReact } from "ag-grid-react";
import type { ColDef } from "ag-grid-community";
import "ag-grid-community/styles/ag-grid.css";
import "ag-grid-community/styles/ag-theme-quartz.css";

type AnalyticsGridProps<T> = {
  rows: T[];
  columns: ColDef<T>[];
  height?: number;
  onRowClick?: (row: T) => void;
};

export function AnalyticsGrid<T extends object>({
  rows,
  columns,
  height = 420,
  onRowClick,
}: AnalyticsGridProps<T>) {
  return (
    <div className="ag-theme-quartz nps-grid" style={{ height }}>
      <AgGridReact<T>
        rowData={rows}
        columnDefs={columns}
        defaultColDef={{ sortable: true, resizable: true, filter: true }}
        suppressCellFocus
        enableCellTextSelection
        rowHeight={38}
        headerHeight={38}
        onRowClicked={(event) => event.data && onRowClick?.(event.data)}
      />
    </div>
  );
}
```

- [ ] **Step 4: Create Tabs primitive**

Create `frontend/src/components/ui/Tabs.tsx`:

```tsx
type TabItem = {
  key: string;
  label: string;
};

type TabsProps = {
  items: TabItem[];
  value: string;
  onChange: (value: string) => void;
};

export function Tabs({ items, value, onChange }: TabsProps) {
  return (
    <div className="tabs" role="tablist">
      {items.map((item) => (
        <button
          key={item.key}
          className={`tab ${item.key === value ? "active" : ""}`}
          type="button"
          role="tab"
          aria-selected={item.key === value}
          onClick={() => onChange(item.key)}
        >
          {item.label}
        </button>
      ))}
    </div>
  );
}
```

- [ ] **Step 5: Create Drawer primitive**

Create `frontend/src/components/ui/Drawer.tsx`:

```tsx
import type { ReactNode } from "react";

type DrawerProps = {
  open: boolean;
  title: string;
  children: ReactNode;
  onClose: () => void;
};

export function Drawer({ open, title, children, onClose }: DrawerProps) {
  if (!open) return null;
  return (
    <div className="drawer-layer">
      <button className="drawer-backdrop" type="button" aria-label="关闭抽屉背景" onClick={onClose} />
      <aside className="drawer" aria-label={title}>
        <div className="drawer-head">
          <h2>{title}</h2>
          <button className="icon-button" type="button" onClick={onClose} aria-label="关闭">×</button>
        </div>
        <div className="drawer-body">{children}</div>
      </aside>
    </div>
  );
}
```

- [ ] **Step 6: Add component CSS**

Append to `frontend/src/styles.css`:

```css
.tabs {
  display: inline-flex;
  gap: 4px;
  padding: 4px;
  border: 1px solid rgba(24, 24, 24, 0.1);
  border-radius: 10px;
  background: #fff;
}

.tab {
  border: 0;
  border-radius: 7px;
  background: transparent;
  color: rgba(24, 24, 24, 0.62);
  cursor: pointer;
  font-weight: 700;
  padding: 7px 10px;
}

.tab.active {
  background: #b4d719;
  color: #1e2f2b;
}

.drawer-layer {
  position: fixed;
  inset: 0;
  z-index: 40;
  display: grid;
  grid-template-columns: 1fr minmax(360px, 560px);
}

.drawer-backdrop {
  border: 0;
  background: rgba(24, 24, 24, 0.18);
}

.drawer {
  background: #fff;
  border-left: 1px solid rgba(24, 24, 24, 0.12);
  box-shadow: -12px 0 36px rgba(24, 24, 24, 0.14);
  min-width: 0;
  overflow: hidden;
}

.drawer-head {
  align-items: center;
  border-bottom: 1px solid rgba(24, 24, 24, 0.1);
  display: flex;
  justify-content: space-between;
  padding: 14px 16px;
}

.drawer-body {
  height: calc(100vh - 61px);
  overflow: auto;
  padding: 16px;
}

.icon-button {
  align-items: center;
  background: #181818;
  border: 0;
  border-radius: 8px;
  color: #fcede0;
  cursor: pointer;
  display: inline-flex;
  height: 30px;
  justify-content: center;
  width: 30px;
}

.nps-grid {
  --ag-active-color: #b4d719;
  --ag-row-hover-color: #f7f8f2;
  --ag-header-background-color: #fbfcf7;
  --ag-border-color: rgba(24, 24, 24, 0.1);
  --ag-font-size: 13px;
  width: 100%;
}
```

- [ ] **Step 7: Verify frontend build**

Run:

```bash
cd frontend
npm run build
```

Expected: build passes.

- [ ] **Step 8: Commit**

```bash
git add frontend/src/components/charts/chartTypes.ts frontend/src/components/charts/UniversalChart.tsx frontend/src/components/grid/AnalyticsGrid.tsx frontend/src/components/ui/Tabs.tsx frontend/src/components/ui/Drawer.tsx frontend/src/styles.css
git commit -m "feat: add NPS chart grid drawer primitives"
```

---

## Task 9: Build Month Dashboard And Board Workbench UI

**Files:**
- Create: `frontend/src/components/MonthDashboardPage.tsx`
- Create: `frontend/src/components/BoardWorkbenchPage.tsx`
- Modify: `frontend/src/App.tsx`
- Modify: `frontend/src/styles.css`

- [ ] **Step 1: Create month dashboard page**

Create `frontend/src/components/MonthDashboardPage.tsx`:

```tsx
import type { AnalysisObjectSummary, MonthDashboardResponse, MonthSummary } from "../types/workbench";
import { UniversalChart } from "./charts/UniversalChart";
import { AnalyticsGrid } from "./grid/AnalyticsGrid";

type MonthDashboardPageProps = {
  months: MonthSummary[];
  selectedMonth: string;
  dashboard: MonthDashboardResponse | null;
  objects: AnalysisObjectSummary[];
  onMonthChange: (month: string) => void;
  onSelectBoard: (object: AnalysisObjectSummary) => void;
};

export function MonthDashboardPage({
  months,
  selectedMonth,
  dashboard,
  objects,
  onMonthChange,
  onSelectBoard,
}: MonthDashboardPageProps) {
  const boardObjects = objects.filter((item) => item.analysis_level === "board");
  const chartSeries = [
    {
      name: "NPS 化指标",
      data: dashboard?.board_metrics.map((item) => Math.round(((item.metric.nps_like as number | null) ?? 0) * 100)) ?? [],
      color: "#B4D719",
    },
  ];
  return (
    <main className="page-shell">
      <section className="page-toolbar">
        <div>
          <p className="eyebrow">Month Axis</p>
          <h1>月度经营驾驶舱</h1>
        </div>
        <select value={selectedMonth} onChange={(event) => onMonthChange(event.target.value)}>
          {months.map((month) => (
            <option key={month.period_key} value={month.period_key}>
              {month.period_key} · {month.response_count} 样本
            </option>
          ))}
        </select>
      </section>

      <section className="metric-strip">
        <article className="metric-card primary">
          <span>整体 NPS</span>
          <strong>{formatPercent(dashboard?.overall?.metric.nps_like)}</strong>
          <small>{dashboard?.overall?.metric.n ?? 0} 样本</small>
        </article>
        <article className="metric-card">
          <span>Promoter</span>
          <strong>{dashboard?.overall?.metric.promoter_count ?? 0}</strong>
          <small>9-10 分</small>
        </article>
        <article className="metric-card">
          <span>Passive</span>
          <strong>{dashboard?.overall?.metric.passive_count ?? 0}</strong>
          <small>7-8 分</small>
        </article>
        <article className="metric-card">
          <span>Detractor</span>
          <strong>{dashboard?.overall?.metric.detractor_count ?? 0}</strong>
          <small>0-6 分</small>
        </article>
      </section>

      <section className="split-layout">
        <div className="panel">
          <div className="panel-head"><h2>同级板块 NPS 化指标</h2></div>
          <UniversalChart
            buckets={(dashboard?.board_metrics ?? []).map((item) => ({ label: item.display_name }))}
            series={chartSeries}
            height={340}
          />
        </div>
        <div className="panel">
          <div className="panel-head"><h2>板块对象</h2></div>
          <AnalyticsGrid
            rows={boardObjects}
            height={340}
            onRowClick={onSelectBoard}
            columns={[
              { field: "display_name", headerName: "板块", pinned: "left", width: 150 },
              { field: "answered_count", headerName: "作答", width: 100 },
              { field: "comparable_group", headerName: "可比较分组", width: 180 },
              { field: "business_domain", headerName: "业务域", width: 140 },
            ]}
          />
        </div>
      </section>
    </main>
  );
}

function formatPercent(value: unknown) {
  if (typeof value !== "number") return "-";
  return `${Math.round(value * 100)}`;
}
```

- [ ] **Step 2: Create board workbench page**

Create `frontend/src/components/BoardWorkbenchPage.tsx`:

```tsx
import type { AnalysisObjectSummary, MonthDashboardResponse } from "../types/workbench";
import { AnalyticsGrid } from "./grid/AnalyticsGrid";
import { UniversalChart } from "./charts/UniversalChart";

type BoardWorkbenchPageProps = {
  selectedBoard: AnalysisObjectSummary | null;
  objects: AnalysisObjectSummary[];
  dashboard: MonthDashboardResponse | null;
  onSelectObject: (object: AnalysisObjectSummary) => void;
};

export function BoardWorkbenchPage({
  selectedBoard,
  objects,
  dashboard,
  onSelectObject,
}: BoardWorkbenchPageProps) {
  const childObjects = selectedBoard
    ? objects.filter((item) => item.parent_object_id === selectedBoard.object_id || item.business_domain === selectedBoard.business_domain)
    : objects.filter((item) => item.analysis_level === "board");
  return (
    <main className="page-shell">
      <section className="page-toolbar">
        <div>
          <p className="eyebrow">Board Workbench</p>
          <h1>{selectedBoard?.display_name ?? "板块分析工作台"}</h1>
        </div>
      </section>
      <section className="split-layout wide-left">
        <div className="panel">
          <div className="panel-head"><h2>逐级下钻</h2></div>
          <AnalyticsGrid
            rows={childObjects}
            height={520}
            onRowClick={onSelectObject}
            columns={[
              { field: "display_name", headerName: "分析对象", pinned: "left", width: 190 },
              { field: "analysis_level", headerName: "层级", width: 120 },
              { field: "answered_count", headerName: "作答", width: 100 },
              { field: "reached_count", headerName: "触达", width: 100 },
              { field: "comparable_group", headerName: "可比较分组", width: 180 },
            ]}
          />
        </div>
        <div className="panel">
          <div className="panel-head"><h2>同级指标参考</h2></div>
          <UniversalChart
            buckets={(dashboard?.board_metrics ?? []).map((item) => ({ label: item.display_name }))}
            series={[
              {
                name: "NPS 化指标",
                data: dashboard?.board_metrics.map((item) => Math.round(((item.metric.nps_like as number | null) ?? 0) * 100)) ?? [],
                color: "#3A534E",
              },
            ]}
            chartType="bar"
            height={300}
          />
        </div>
      </section>
    </main>
  );
}
```

- [ ] **Step 3: Wire pages in App**

Replace `frontend/src/App.tsx` with:

```tsx
import { useEffect, useMemo, useState } from "react";
import {
  fetchAnalysisObjects,
  fetchMonthDashboard,
  fetchMonths,
} from "./api";
import { BoardWorkbenchPage } from "./components/BoardWorkbenchPage";
import { MonthDashboardPage } from "./components/MonthDashboardPage";
import { Tabs } from "./components/ui/Tabs";
import type { AnalysisObjectSummary, MonthDashboardResponse, MonthSummary } from "./types/workbench";
import "./styles.css";

export default function App() {
  const [months, setMonths] = useState<MonthSummary[]>([]);
  const [selectedMonth, setSelectedMonth] = useState("");
  const [dashboard, setDashboard] = useState<MonthDashboardResponse | null>(null);
  const [objects, setObjects] = useState<AnalysisObjectSummary[]>([]);
  const [selectedBoardId, setSelectedBoardId] = useState<string | null>(null);
  const [tab, setTab] = useState("dashboard");

  useEffect(() => {
    fetchMonths().then((items) => {
      setMonths(items);
      setSelectedMonth((current) => current || items[0]?.period_key || "");
    });
  }, []);

  useEffect(() => {
    if (!selectedMonth) return;
    fetchMonthDashboard(selectedMonth).then(setDashboard);
    fetchAnalysisObjects(selectedMonth).then(setObjects);
  }, [selectedMonth]);

  const selectedBoard = useMemo(
    () => objects.find((item) => item.object_id === selectedBoardId) ?? null,
    [objects, selectedBoardId],
  );

  return (
    <div className="app-shell">
      <header className="app-header">
        <div>
          <p className="eyebrow">AI Native NPS</p>
          <h1>NPS 问卷管理与分析系统</h1>
        </div>
        <Tabs
          value={tab}
          onChange={setTab}
          items={[
            { key: "dashboard", label: "月度驾驶舱" },
            { key: "workbench", label: "板块分析" },
          ]}
        />
      </header>
      {tab === "dashboard" ? (
        <MonthDashboardPage
          months={months}
          selectedMonth={selectedMonth}
          dashboard={dashboard}
          objects={objects}
          onMonthChange={setSelectedMonth}
          onSelectBoard={(board) => {
            setSelectedBoardId(board.object_id);
            setTab("workbench");
          }}
        />
      ) : (
        <BoardWorkbenchPage
          selectedBoard={selectedBoard}
          objects={objects}
          dashboard={dashboard}
          onSelectObject={(object) => object.analysis_level === "board" && setSelectedBoardId(object.object_id)}
        />
      )}
    </div>
  );
}
```

- [ ] **Step 4: Add page CSS**

Append to `frontend/src/styles.css`:

```css
.app-shell {
  background: #f7f8f2;
  color: #181818;
  min-height: 100vh;
}

.app-header {
  align-items: center;
  border-bottom: 1px solid rgba(24, 24, 24, 0.1);
  display: flex;
  justify-content: space-between;
  padding: 18px 24px;
}

.app-header h1,
.page-toolbar h1 {
  font-size: 24px;
  letter-spacing: 0;
  margin: 0;
}

.eyebrow {
  color: rgba(24, 24, 24, 0.42);
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-size: 11px;
  font-weight: 800;
  letter-spacing: 0.12em;
  margin: 0 0 6px;
  text-transform: uppercase;
}

.page-shell {
  padding: 18px 24px 28px;
}

.page-toolbar {
  align-items: center;
  display: flex;
  justify-content: space-between;
  margin-bottom: 14px;
}

.page-toolbar select {
  background: #fff;
  border: 1px solid rgba(24, 24, 24, 0.14);
  border-radius: 10px;
  color: #181818;
  min-width: 260px;
  padding: 10px 12px;
}

.metric-strip {
  display: grid;
  gap: 10px;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  margin-bottom: 12px;
}

.metric-card {
  background: #fff;
  border: 1px solid rgba(24, 24, 24, 0.1);
  border-radius: 12px;
  padding: 14px;
}

.metric-card.primary {
  background: #ecf5b9;
  border-color: rgba(180, 215, 25, 0.72);
}

.metric-card span,
.metric-card small {
  color: rgba(24, 24, 24, 0.58);
  display: block;
  font-size: 12px;
}

.metric-card strong {
  display: block;
  font-size: 30px;
  line-height: 1.1;
  margin: 6px 0;
}

.split-layout {
  display: grid;
  gap: 12px;
  grid-template-columns: 1fr 1fr;
}

.split-layout.wide-left {
  grid-template-columns: minmax(0, 1.35fr) minmax(320px, 0.65fr);
}

.panel {
  background: #fff;
  border: 1px solid rgba(24, 24, 24, 0.1);
  border-radius: 14px;
  min-width: 0;
  overflow: hidden;
}

.panel-head {
  align-items: center;
  background: #fbfcf7;
  border-bottom: 1px solid rgba(24, 24, 24, 0.1);
  display: flex;
  justify-content: space-between;
  padding: 12px 14px;
}

.panel-head h2 {
  font-size: 15px;
  margin: 0;
}

@media (max-width: 900px) {
  .app-header,
  .page-toolbar {
    align-items: stretch;
    flex-direction: column;
    gap: 12px;
  }

  .metric-strip,
  .split-layout,
  .split-layout.wide-left {
    grid-template-columns: 1fr;
  }
}
```

- [ ] **Step 5: Verify build**

Run:

```bash
cd frontend
npm run build
```

Expected: build passes.

- [ ] **Step 6: Commit**

```bash
git add frontend/src/components/MonthDashboardPage.tsx frontend/src/components/BoardWorkbenchPage.tsx frontend/src/App.tsx frontend/src/styles.css
git commit -m "feat: build month dashboard board workbench"
```

---

## Task 10: Add Survey Context, Raw Data, And Harness UI

**Files:**
- Create: `frontend/src/components/SurveyContextDrawer.tsx`
- Create: `frontend/src/components/RawDataBrowserPage.tsx`
- Modify: `frontend/src/components/HarnessDrawer.tsx`
- Modify: `frontend/src/App.tsx`
- Modify: `frontend/src/styles.css`

- [ ] **Step 1: Create survey context drawer**

Create `frontend/src/components/SurveyContextDrawer.tsx`:

```tsx
import ReactFlow, { Background, Controls } from "reactflow";
import "reactflow/dist/style.css";
import type { SurveyContextResponse } from "../types/workbench";
import { Drawer } from "./ui/Drawer";
import { Tabs } from "./ui/Tabs";
import { useMemo, useState } from "react";

type SurveyContextDrawerProps = {
  open: boolean;
  context: SurveyContextResponse | null;
  onClose: () => void;
};

export function SurveyContextDrawer({ open, context, onClose }: SurveyContextDrawerProps) {
  const [tab, setTab] = useState("original");
  const flowNodes = useMemo(
    () =>
      context?.graph.nodes.map((node, index) => ({
        id: node.id,
        position: { x: (index % 4) * 240, y: Math.floor(index / 4) * 110 },
        data: { label: node.label },
        type: "default",
      })) ?? [],
    [context],
  );
  const flowEdges = useMemo(
    () =>
      context?.graph.edges.map((edge) => ({
        id: `${edge.source}-${edge.target}-${edge.label}`,
        source: edge.source,
        target: edge.target,
        label: edge.label,
      })) ?? [],
    [context],
  );
  return (
    <Drawer open={open} title="问卷上下文" onClose={onClose}>
      <Tabs
        value={tab}
        onChange={setTab}
        items={[
          { key: "original", label: "原始呈现" },
          { key: "graph", label: "跳转路径" },
          { key: "history", label: "变迁历史" },
        ]}
      />
      {tab === "original" && (
        <div className="survey-sections">
          {context?.original_sections.map((section) => (
            <section key={section.section_key} className="survey-section">
              <h3>{section.display_name}</h3>
              {section.questions.map((question) => (
                <article key={question.question_id} className="survey-question">
                  <strong>{question.display_name}</strong>
                  <span>{question.question_type} · 触达 {question.reached_count}</span>
                  {question.options.length > 0 && <p>{question.options.join(" / ")}</p>}
                </article>
              ))}
            </section>
          ))}
        </div>
      )}
      {tab === "graph" && (
        <div className="survey-flow">
          <ReactFlow nodes={flowNodes} edges={flowEdges} fitView>
            <Background />
            <Controls />
          </ReactFlow>
        </div>
      )}
      {tab === "history" && (
        <div className="survey-sections">
          {context?.change_history.length ? context.change_history.map((item, index) => (
            <article key={`${item.change_type}-${index}`} className="survey-question">
              <strong>{item.change_type}</strong>
              <span>置信度 {Math.round(item.confidence * 100)}%</span>
              <p>{item.summary}</p>
            </article>
          )) : <p className="muted">暂无跨月变迁记录。</p>}
        </div>
      )}
    </Drawer>
  );
}
```

- [ ] **Step 2: Create raw data browser page**

Create `frontend/src/components/RawDataBrowserPage.tsx`:

```tsx
import type { RawAnswerPage } from "../types/workbench";
import { AnalyticsGrid } from "./grid/AnalyticsGrid";

type RawDataBrowserPageProps = {
  data: RawAnswerPage | null;
};

export function RawDataBrowserPage({ data }: RawDataBrowserPageProps) {
  return (
    <main className="page-shell">
      <section className="page-toolbar">
        <div>
          <p className="eyebrow">Validation Layer</p>
          <h1>原始数据浏览与验证</h1>
        </div>
        <button className="primary-button" type="button">下载当前结果</button>
      </section>
      <div className="panel">
        <div className="panel-head"><h2>答案长表</h2></div>
        <AnalyticsGrid
          rows={data?.rows ?? []}
          height={620}
          columns={[
            { field: "source_id", headerName: "样本", pinned: "left", width: 140 },
            { field: "period_key", headerName: "月份", width: 110 },
            { field: "business_domain", headerName: "业务域", width: 130 },
            { field: "question_text", headerName: "问题", width: 260 },
            { field: "answer_kind", headerName: "答案类型", width: 120 },
            { field: "answer_value", headerName: "答案", width: 140 },
            { field: "option_label", headerName: "选项", width: 160 },
            { field: "text_value", headerName: "主观文本", width: 300 },
            { field: "node_state", headerName: "状态", width: 110 },
          ]}
        />
      </div>
    </main>
  );
}
```

- [ ] **Step 3: Wire survey and raw data into App**

Modify `frontend/src/App.tsx` imports:

```tsx
  fetchRawAnswers,
  fetchSurveyContext,
```

Add imports:

```tsx
import { RawDataBrowserPage } from "./components/RawDataBrowserPage";
import { SurveyContextDrawer } from "./components/SurveyContextDrawer";
import type { RawAnswerPage, SurveyContextResponse } from "./types/workbench";
```

Add state:

```tsx
  const [surveyContext, setSurveyContext] = useState<SurveyContextResponse | null>(null);
  const [rawAnswers, setRawAnswers] = useState<RawAnswerPage | null>(null);
  const [surveyOpen, setSurveyOpen] = useState(false);
```

Inside the month effect, fetch survey context and raw answers:

```tsx
    fetchSurveyContext(selectedMonth).then(setSurveyContext);
    fetchRawAnswers(selectedMonth, { limit: 25 }).then(setRawAnswers);
```

Add tabs:

```tsx
            { key: "raw", label: "原始数据" },
```

Add header button:

```tsx
        <button className="secondary-button" type="button" onClick={() => setSurveyOpen(true)}>
          问卷上下文
        </button>
```

Render raw tab and drawer:

```tsx
      {tab === "raw" && <RawDataBrowserPage data={rawAnswers} />}
      <SurveyContextDrawer open={surveyOpen} context={surveyContext} onClose={() => setSurveyOpen(false)} />
```

- [ ] **Step 4: Add CSS**

Append to `frontend/src/styles.css`:

```css
.primary-button,
.secondary-button {
  border-radius: 9px;
  cursor: pointer;
  font-weight: 800;
  padding: 9px 12px;
}

.primary-button {
  background: #181818;
  border: 1px solid #181818;
  color: #fcede0;
}

.secondary-button {
  background: #fff;
  border: 1px solid rgba(24, 24, 24, 0.12);
  color: #1e2f2b;
}

.survey-sections {
  display: grid;
  gap: 12px;
  margin-top: 14px;
}

.survey-section,
.survey-question {
  border: 1px solid rgba(24, 24, 24, 0.1);
  border-radius: 12px;
  padding: 12px;
}

.survey-section h3,
.survey-question strong {
  display: block;
  margin: 0 0 6px;
}

.survey-question span,
.muted {
  color: rgba(24, 24, 24, 0.56);
  font-size: 12px;
}

.survey-question p {
  color: rgba(24, 24, 24, 0.7);
  font-size: 13px;
  line-height: 1.5;
  margin: 8px 0 0;
}

.survey-flow {
  border: 1px solid rgba(24, 24, 24, 0.1);
  border-radius: 12px;
  height: 620px;
  margin-top: 14px;
  overflow: hidden;
}
```

- [ ] **Step 5: Verify build**

Run:

```bash
cd frontend
npm run build
```

Expected: build passes.

- [ ] **Step 6: Commit**

```bash
git add frontend/src/components/SurveyContextDrawer.tsx frontend/src/components/RawDataBrowserPage.tsx frontend/src/components/HarnessDrawer.tsx frontend/src/App.tsx frontend/src/styles.css
git commit -m "feat: add survey context raw data UI"
```

---

## Task 11: End-To-End Validation With Real Data

**Files:**
- Modify: `docs/phase1_vertical_slice_acceptance.md`
- Create: `docs/p0_redesign_validation.md`

- [ ] **Step 1: Run backend tests**

Run:

```bash
PYTHONPATH=src $HOME/.base-env/bin/pytest -q
```

Expected: all tests pass.

- [ ] **Step 2: Rebuild and initialize database**

Run:

```bash
alembic upgrade head
PYTHONPATH=src $HOME/.base-env/bin/nps init-data --path npx.xlsx --sheet-index 0 --reset
```

Expected: Alembic reaches head; init output includes detected business months and database IDs.

- [ ] **Step 3: Start backend**

Run:

```bash
PYTHONPATH=src $HOME/.base-env/bin/nps serve --host 127.0.0.1 --port 8000
```

Expected: server starts at `http://127.0.0.1:8000`.

- [ ] **Step 4: Verify API responses**

In another shell, run:

```bash
curl -s http://127.0.0.1:8000/api/months
curl -s http://127.0.0.1:8000/api/months/$(curl -s http://127.0.0.1:8000/api/months | python -c 'import json,sys; print(json.load(sys.stdin)[0]["period_key"])')/dashboard
```

Expected: first response is a non-empty JSON array; second response contains `overall` and `board_metrics`.

- [ ] **Step 5: Build frontend**

Run:

```bash
cd frontend
npm run build
```

Expected: build passes.

- [ ] **Step 6: Browser validation**

Run frontend:

```bash
cd frontend
npm run dev -- --port 5173
```

Open `http://127.0.0.1:5173` in the in-app browser and verify:

- Month selector shows business months from `提交月份`.
- Overall NPS card has sample count and NPS-like value.
- Board chart and grid show same-level board objects.
- Clicking a board opens board workbench.
- Survey context drawer opens original view and path graph.
- Raw data page shows readable answer long table.
- No console errors.
- No broken encoding.
- No horizontal overflow at desktop width.

- [ ] **Step 7: Create validation doc**

Create `docs/p0_redesign_validation.md`:

```markdown
# P0 Redesign Validation

Date: 2026-05-16

## Backend

- `pytest -q`: passed
- `alembic upgrade head`: passed
- `nps init-data --path npx.xlsx --sheet-index 0 --reset`: passed

## API

- `/api/months`: returned business months from `提交月份`
- `/api/months/{period_key}/dashboard`: returned overall and board metrics
- `/api/months/{period_key}/analysis-objects`: returned level-aware objects
- `/api/months/{period_key}/survey-context`: returned original sections and graph
- `/api/months/{period_key}/raw-answers`: returned readable answer long table

## Frontend

- `npm run build`: passed
- Browser URL: `http://127.0.0.1:5173`
- Month-first dashboard: verified
- Board workbench: verified
- Survey context drawer: verified
- Raw data browser: verified
- Console errors: none observed
```

- [ ] **Step 8: Commit**

```bash
git add docs/p0_redesign_validation.md docs/phase1_vertical_slice_acceptance.md
git commit -m "docs: record P0 redesign validation"
```

---

## Self-Review Checklist

- Spec coverage: Tasks cover month-first import, questionnaire reverse engineering, level-aware analysis objects, same-level dashboard comparison, board drilldown, raw answer validation, survey context views, model/LLM Harness transparency, and Prism-grade chart/table implementation.
- Placeholder scan: This plan contains no unfilled placeholder markers and no vague implementation steps without commands or code.
- Type consistency: Backend schema names match frontend type names where API payloads cross the boundary.
- Execution order: Database contract lands before importer and API work; API work lands before frontend integration; validation happens last.
- Risk note: The AG Grid and ECharts dependency install is isolated to Task 7 so frontend package changes can be reviewed separately.
