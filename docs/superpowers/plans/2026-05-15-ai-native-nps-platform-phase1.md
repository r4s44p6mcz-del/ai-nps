# AI Native NPS Platform Phase 1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the first executable vertical slice of the AI Native NPS system: import the current Excel into PostgreSQL, infer questionnaire structure, construct the semantic analysis graph, run the endurance/charging analysis path, generate evidence and issue cards, and expose the result in a lightweight UI.

**Architecture:** PostgreSQL stores raw Excel facts, questionnaire structure, semantic graph nodes/edges, AI Harness metadata, and analysis outputs. Python provides import, structure inference, analysis tools, LLM Harness interfaces, API endpoints, and testable pipelines; React provides the first workbench UI. dbt is a separate offline project that reads PostgreSQL for validation and marts, not the online analysis engine.

**Tech Stack:** Python 3.12, uv, FastAPI, SQLAlchemy 2, Alembic, Pydantic, pandas/openpyxl, pytest, PostgreSQL, React + Vite + TypeScript, TanStack Query, React Flow, Recharts, dbt-postgres.

---

## Scope Check

The confirmed design covers many subsystems. This plan intentionally implements the first vertical slice instead of the entire future platform.

This phase delivers:

- Project scaffold and configuration.
- PostgreSQL schema migration for `raw`, `core`, `semantic`, `ai`, and `analytics`.
- Excel import for `NPS—VOC -4月 - PNPS.xlsx`.
- Automatic questionnaire structure inference with deterministic rules and an LLM adapter boundary.
- Survey path and semantic graph construction for the full questionnaire, with the endurance/charging path used as the primary acceptance path.
- Analysis tools for metric, segment comparison, option co-occurrence, driver diagnostics, LLM semantic extraction through a provider interface, evidence synthesis, and issue card generation.
- FastAPI endpoints for periods, questionnaire graph, node analysis, LLM run transparency, evidence matrix, and issue cards.
- A lightweight front-end workbench.
- A separate `dbt_nps/` offline project.

This phase does not deliver full enterprise permissions, real-time streaming imports, task assignment workflows, or a model marketplace.

Current repository note: `/Users/yr/ai/nps` is not a git repository. Each task ends with a verification checkpoint instead of a git commit. If the workspace is later initialized as a git repository, add commits at the same checkpoints.

## File Structure

Create these files and directories:

```text
/Users/yr/ai/nps/
  pyproject.toml
  README.md
  .env.example
  alembic.ini
  alembic/
    env.py
    versions/
      20260515_0001_initial_nps_schema.py
  src/
    nps_platform/
      __init__.py
      config.py
      db.py
      cli.py
      models/
        __init__.py
        raw.py
        core.py
        semantic.py
        ai.py
        analytics.py
      schemas/
        __init__.py
        api.py
        llm.py
      importers/
        __init__.py
        excel_importer.py
      inference/
        __init__.py
        question_rules.py
        survey_builder.py
        path_templates.py
      analysis/
        __init__.py
        metrics.py
        segments.py
        cooccurrence.py
        drivers.py
        evidence.py
        issue_cards.py
        pipeline.py
      llm/
        __init__.py
        providers.py
        prompts.py
        semantic_tasks.py
      api/
        __init__.py
        app.py
        routes_imports.py
        routes_survey.py
        routes_analysis.py
        routes_ai.py
  tests/
    conftest.py
    fixtures/
      make_excel_fixture.py
    test_config.py
    test_excel_importer.py
    test_question_rules.py
    test_survey_builder.py
    test_metrics.py
    test_evidence_issue_cards.py
    test_api_smoke.py
  frontend/
    package.json
    index.html
    src/
      main.tsx
      api.ts
      App.tsx
      components/
        Layout.tsx
        PeriodSelector.tsx
        SurveyGraph.tsx
        NodeAnalysisPanel.tsx
        EvidenceMatrix.tsx
        IssueCardList.tsx
        LlmRunPanel.tsx
      styles.css
  dbt_nps/
    dbt_project.yml
    profiles.example.yml
    models/
      sources.yml
      staging/
        stg_raw_excel_row.sql
        stg_core_question_node.sql
      intermediate/
        int_answer_long.sql
        int_survey_path.sql
      marts/
        mart_monthly_nps_overview.sql
        mart_issue_card_tracking.sql
        mart_model_evidence_matrix.sql
```

Existing scripts under `scripts/` remain as reference material until their logic is migrated and covered by tests.

## Execution Commands

Use these commands throughout the plan:

```bash
cd /Users/yr/ai/nps
uv venv "$HOME/.base-env"
source "$HOME/.base-env/bin/activate"
uv pip install -e ".[dev]"
pytest -q
```

For PostgreSQL-backed steps, set:

```bash
export DATABASE_URL="postgresql+psycopg://postgres:postgres@localhost:5432/nps"
```

If the local PostgreSQL uses another user, password, host, port, or database, update `DATABASE_URL` before running Alembic or import commands.

---

### Task 1: Project Scaffold And Configuration

**Files:**
- Create: `/Users/yr/ai/nps/pyproject.toml`
- Create: `/Users/yr/ai/nps/.env.example`
- Create: `/Users/yr/ai/nps/README.md`
- Create: `/Users/yr/ai/nps/src/nps_platform/__init__.py`
- Create: `/Users/yr/ai/nps/src/nps_platform/config.py`
- Create: `/Users/yr/ai/nps/src/nps_platform/cli.py`
- Test: `/Users/yr/ai/nps/tests/test_config.py`

- [ ] **Step 1: Write the failing config test**

```python
# /Users/yr/ai/nps/tests/test_config.py
from nps_platform.config import Settings


def test_settings_uses_database_url_from_env(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://u:p@localhost:5432/nps")
    settings = Settings()
    assert settings.database_url == "postgresql+psycopg://u:p@localhost:5432/nps"
    assert settings.default_llm_provider == "fake"


def test_settings_has_project_root():
    settings = Settings()
    assert settings.project_root.name == "nps"
```

- [ ] **Step 2: Run the test and verify it fails**

Run:

```bash
source "$HOME/.base-env/bin/activate"
pytest tests/test_config.py -q
```

Expected: FAIL because `nps_platform.config` does not exist.

- [ ] **Step 3: Create `pyproject.toml`**

```toml
[project]
name = "nps-platform"
version = "0.1.0"
description = "AI Native NPS questionnaire management and analysis platform"
requires-python = ">=3.12"
dependencies = [
  "alembic>=1.13",
  "fastapi>=0.115",
  "httpx>=0.27",
  "numpy>=2.0",
  "openpyxl>=3.1",
  "pandas>=2.2",
  "psycopg[binary]>=3.2",
  "pydantic>=2.8",
  "pydantic-settings>=2.4",
  "python-dotenv>=1.0",
  "scikit-learn>=1.5",
  "scipy>=1.14",
  "sqlalchemy>=2.0",
  "typer>=0.12",
  "uvicorn>=0.30"
]

[project.optional-dependencies]
dev = [
  "pytest>=8.3",
  "pytest-cov>=5.0",
  "ruff>=0.6"
]

[project.scripts]
nps = "nps_platform.cli:app"

[build-system]
requires = ["setuptools>=72", "wheel"]
build-backend = "setuptools.build_meta"

[tool.setuptools.packages.find]
where = ["src"]

[tool.pytest.ini_options]
pythonpath = ["src"]
testpaths = ["tests"]

[tool.ruff]
line-length = 100
target-version = "py312"

[tool.ruff.lint]
select = ["E", "F", "I", "UP", "B"]
```

- [ ] **Step 4: Create `.env.example`**

```bash
DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/nps
NPS_EXCEL_PATH=/Users/yr/ai/nps/NPS—VOC -4月 - PNPS.xlsx
DEFAULT_LLM_PROVIDER=fake
DEEPSEEK_API_KEY=
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-v4
LLM_MAX_CONCURRENCY=2
LLM_BATCH_SIZE=80
```

- [ ] **Step 5: Create `config.py`**

```python
# /Users/yr/ai/nps/src/nps_platform/config.py
from functools import cached_property
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/nps"
    nps_excel_path: Path = Path("/Users/yr/ai/nps/NPS—VOC -4月 - PNPS.xlsx")
    default_llm_provider: str = "fake"
    deepseek_api_key: str = ""
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_model: str = "deepseek-v4"
    llm_max_concurrency: int = 2
    llm_batch_size: int = 80

    @cached_property
    def project_root(self) -> Path:
        return Path(__file__).resolve().parents[2]
```

- [ ] **Step 6: Create package and CLI stubs**

```python
# /Users/yr/ai/nps/src/nps_platform/__init__.py
__all__ = ["__version__"]

__version__ = "0.1.0"
```

```python
# /Users/yr/ai/nps/src/nps_platform/cli.py
import typer

from nps_platform.config import Settings

app = typer.Typer(help="AI Native NPS platform commands")


@app.command()
def show_config() -> None:
    settings = Settings()
    typer.echo(f"database_url={settings.database_url}")
    typer.echo(f"nps_excel_path={settings.nps_excel_path}")
    typer.echo(f"default_llm_provider={settings.default_llm_provider}")
```

- [ ] **Step 7: Create `README.md`**

```markdown
# AI Native NPS Platform

This repository contains the first vertical slice of the NPS questionnaire management and analysis platform.

## Local setup

```bash
cd /Users/yr/ai/nps
uv venv "$HOME/.base-env"
source "$HOME/.base-env/bin/activate"
uv pip install -e ".[dev]"
pytest -q
```

## PostgreSQL

Set `DATABASE_URL` before running migrations or imports:

```bash
export DATABASE_URL="postgresql+psycopg://postgres:postgres@localhost:5432/nps"
```
```

- [ ] **Step 8: Install dependencies and verify the test passes**

Run:

```bash
uv venv "$HOME/.base-env"
source "$HOME/.base-env/bin/activate"
uv pip install -e ".[dev]"
pytest tests/test_config.py -q
```

Expected: PASS.

- [ ] **Step 9: Verification checkpoint**

Run:

```bash
pytest tests/test_config.py -q
```

Expected: `2 passed`.

---

### Task 2: Database Models And Alembic Migration

**Files:**
- Create: `/Users/yr/ai/nps/src/nps_platform/db.py`
- Create: `/Users/yr/ai/nps/src/nps_platform/models/__init__.py`
- Create: `/Users/yr/ai/nps/src/nps_platform/models/raw.py`
- Create: `/Users/yr/ai/nps/src/nps_platform/models/core.py`
- Create: `/Users/yr/ai/nps/src/nps_platform/models/semantic.py`
- Create: `/Users/yr/ai/nps/src/nps_platform/models/ai.py`
- Create: `/Users/yr/ai/nps/src/nps_platform/models/analytics.py`
- Create: `/Users/yr/ai/nps/alembic.ini`
- Create: `/Users/yr/ai/nps/alembic/env.py`
- Create: `/Users/yr/ai/nps/alembic/versions/20260515_0001_initial_nps_schema.py`
- Test: `/Users/yr/ai/nps/tests/test_db_metadata.py`

- [ ] **Step 1: Write the failing metadata test**

```python
# /Users/yr/ai/nps/tests/test_db_metadata.py
from nps_platform.db import Base
from nps_platform.models import analytics, ai, core, raw, semantic


def test_expected_tables_are_registered():
    assert raw.ImportFile.__tablename__ == "import_file"
    assert core.QuestionNode.__tablename__ == "question_node"
    assert semantic.AnalysisEdge.__tablename__ == "analysis_edge"
    assert ai.LlmTask.__tablename__ == "llm_task"
    assert analytics.IssueCard.__tablename__ == "issue_card"
    assert "raw.import_file" in {f"{t.schema}.{t.name}" for t in Base.metadata.sorted_tables}
```

- [ ] **Step 2: Run the test and verify it fails**

Run:

```bash
pytest tests/test_db_metadata.py -q
```

Expected: FAIL because `nps_platform.db` and model modules do not exist.

- [ ] **Step 3: Create the SQLAlchemy base and session helpers**

```python
# /Users/yr/ai/nps/src/nps_platform/db.py
from collections.abc import Generator

from sqlalchemy import MetaData, create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from nps_platform.config import Settings

NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


def make_engine(database_url: str | None = None):
    settings = Settings()
    return create_engine(database_url or settings.database_url, pool_pre_ping=True)


def make_session_factory(database_url: str | None = None) -> sessionmaker[Session]:
    return sessionmaker(bind=make_engine(database_url), expire_on_commit=False)


def session_scope(database_url: str | None = None) -> Generator[Session, None, None]:
    factory = make_session_factory(database_url)
    session = factory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
```

- [ ] **Step 4: Create model exports**

```python
# /Users/yr/ai/nps/src/nps_platform/models/__init__.py
from nps_platform.models import ai, analytics, core, raw, semantic

__all__ = ["ai", "analytics", "core", "raw", "semantic"]
```

- [ ] **Step 5: Create `raw` models**

```python
# /Users/yr/ai/nps/src/nps_platform/models/raw.py
from datetime import datetime
from uuid import uuid4

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from nps_platform.db import Base


class ImportFile(Base):
    __tablename__ = "import_file"
    __table_args__ = {"schema": "raw"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    file_name: Mapped[str] = mapped_column(String(512), nullable=False)
    file_path: Mapped[str] = mapped_column(Text, nullable=False)
    file_sha256: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    imported_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)


class ImportSheet(Base):
    __tablename__ = "import_sheet"
    __table_args__ = (
        UniqueConstraint("import_file_id", "sheet_name", name="uq_import_sheet_file_sheet"),
        {"schema": "raw"},
    )

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    import_file_id: Mapped[str] = mapped_column(ForeignKey("raw.import_file.id"), nullable=False)
    sheet_name: Mapped[str] = mapped_column(String(255), nullable=False)
    row_count: Mapped[int] = mapped_column(Integer, nullable=False)
    column_count: Mapped[int] = mapped_column(Integer, nullable=False)
    sheet_sha256: Mapped[str] = mapped_column(String(64), nullable=False)


class ExcelColumn(Base):
    __tablename__ = "excel_column"
    __table_args__ = (
        UniqueConstraint("import_sheet_id", "column_index", name="uq_excel_column_sheet_index"),
        {"schema": "raw"},
    )

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    import_sheet_id: Mapped[str] = mapped_column(ForeignKey("raw.import_sheet.id"), nullable=False)
    column_index: Mapped[int] = mapped_column(Integer, nullable=False)
    column_name: Mapped[str] = mapped_column(Text, nullable=False)
    inferred_type: Mapped[str] = mapped_column(String(64), nullable=False)
    sample_values: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)


class ExcelRow(Base):
    __tablename__ = "excel_row"
    __table_args__ = (
        UniqueConstraint("import_sheet_id", "row_index", name="uq_excel_row_sheet_index"),
        {"schema": "raw"},
    )

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    import_sheet_id: Mapped[str] = mapped_column(ForeignKey("raw.import_sheet.id"), nullable=False)
    row_index: Mapped[int] = mapped_column(Integer, nullable=False)
    row_json: Mapped[dict] = mapped_column(JSONB, nullable=False)
```

- [ ] **Step 6: Create `core` models**

```python
# /Users/yr/ai/nps/src/nps_platform/models/core.py
from datetime import datetime
from uuid import uuid4

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from nps_platform.db import Base


class SurveyVersion(Base):
    __tablename__ = "survey_version"
    __table_args__ = {"schema": "core"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    import_sheet_id: Mapped[str] = mapped_column(ForeignKey("raw.import_sheet.id"), nullable=False)
    version_key: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    period_key: Mapped[str] = mapped_column(String(32), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)


class QuestionNode(Base):
    __tablename__ = "question_node"
    __table_args__ = (
        UniqueConstraint("survey_version_id", "source_column", name="uq_question_node_version_column"),
        {"schema": "core"},
    )

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    survey_version_id: Mapped[str] = mapped_column(ForeignKey("core.survey_version.id"), nullable=False)
    source_column: Mapped[str] = mapped_column(Text, nullable=False)
    display_name: Mapped[str] = mapped_column(Text, nullable=False)
    module: Mapped[str] = mapped_column(String(128), nullable=False)
    question_type: Mapped[str] = mapped_column(String(64), nullable=False)
    is_score: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_open_text: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    ordinal: Mapped[int] = mapped_column(Integer, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    evidence_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)


class QuestionOption(Base):
    __tablename__ = "question_option"
    __table_args__ = (
        UniqueConstraint("question_node_id", "option_value", name="uq_question_option_node_value"),
        {"schema": "core"},
    )

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    question_node_id: Mapped[str] = mapped_column(ForeignKey("core.question_node.id"), nullable=False)
    option_value: Mapped[str] = mapped_column(Text, nullable=False)
    option_label: Mapped[str] = mapped_column(Text, nullable=False)
    ordinal: Mapped[int] = mapped_column(Integer, nullable=False)


class QuestionEdge(Base):
    __tablename__ = "question_edge"
    __table_args__ = {"schema": "core"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    survey_version_id: Mapped[str] = mapped_column(ForeignKey("core.survey_version.id"), nullable=False)
    source_question_id: Mapped[str] = mapped_column(ForeignKey("core.question_node.id"), nullable=False)
    target_question_id: Mapped[str] = mapped_column(ForeignKey("core.question_node.id"), nullable=False)
    edge_type: Mapped[str] = mapped_column(String(64), nullable=False)
    condition_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)


class ColumnMapping(Base):
    __tablename__ = "column_mapping"
    __table_args__ = {"schema": "core"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    survey_version_id: Mapped[str] = mapped_column(ForeignKey("core.survey_version.id"), nullable=False)
    raw_column_id: Mapped[str] = mapped_column(ForeignKey("raw.excel_column.id"), nullable=False)
    question_node_id: Mapped[str] = mapped_column(ForeignKey("core.question_node.id"), nullable=False)
    answer_kind: Mapped[str] = mapped_column(String(64), nullable=False)


class Respondent(Base):
    __tablename__ = "respondent"
    __table_args__ = {"schema": "core"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    natural_key: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    attributes_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)


class Response(Base):
    __tablename__ = "response"
    __table_args__ = {"schema": "core"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    survey_version_id: Mapped[str] = mapped_column(ForeignKey("core.survey_version.id"), nullable=False)
    raw_row_id: Mapped[str] = mapped_column(ForeignKey("raw.excel_row.id"), nullable=False)
    respondent_id: Mapped[str | None] = mapped_column(ForeignKey("core.respondent.id"))
    source_id: Mapped[str | None] = mapped_column(String(255))
    attributes_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)


class AnswerScore(Base):
    __tablename__ = "answer_score"
    __table_args__ = {"schema": "core"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    response_id: Mapped[str] = mapped_column(ForeignKey("core.response.id"), nullable=False)
    question_node_id: Mapped[str] = mapped_column(ForeignKey("core.question_node.id"), nullable=False)
    score_value: Mapped[float] = mapped_column(Float, nullable=False)


class AnswerChoice(Base):
    __tablename__ = "answer_choice"
    __table_args__ = {"schema": "core"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    response_id: Mapped[str] = mapped_column(ForeignKey("core.response.id"), nullable=False)
    question_node_id: Mapped[str] = mapped_column(ForeignKey("core.question_node.id"), nullable=False)
    option_value: Mapped[str] = mapped_column(Text, nullable=False)
    raw_value: Mapped[str] = mapped_column(Text, nullable=False)


class AnswerText(Base):
    __tablename__ = "answer_text"
    __table_args__ = {"schema": "core"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    response_id: Mapped[str] = mapped_column(ForeignKey("core.response.id"), nullable=False)
    question_node_id: Mapped[str] = mapped_column(ForeignKey("core.question_node.id"), nullable=False)
    text_value: Mapped[str] = mapped_column(Text, nullable=False)


class ResponseNodeState(Base):
    __tablename__ = "response_node_state"
    __table_args__ = {"schema": "core"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    response_id: Mapped[str] = mapped_column(ForeignKey("core.response.id"), nullable=False)
    question_node_id: Mapped[str] = mapped_column(ForeignKey("core.question_node.id"), nullable=False)
    state: Mapped[str] = mapped_column(String(64), nullable=False)
```

- [ ] **Step 7: Create `semantic`, `ai`, and `analytics` models**

```python
# /Users/yr/ai/nps/src/nps_platform/models/semantic.py
from uuid import uuid4

from sqlalchemy import Float, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from nps_platform.db import Base


class AnalysisPeriod(Base):
    __tablename__ = "analysis_period"
    __table_args__ = {"schema": "semantic"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    period_key: Mapped[str] = mapped_column(String(32), nullable=False, unique=True)
    display_name: Mapped[str] = mapped_column(String(128), nullable=False)


class AnalysisSubject(Base):
    __tablename__ = "analysis_subject"
    __table_args__ = {"schema": "semantic"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    subject_type: Mapped[str] = mapped_column(String(64), nullable=False)
    natural_key: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    payload_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)


class AnswerBundle(Base):
    __tablename__ = "answer_bundle"
    __table_args__ = {"schema": "semantic"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    analysis_subject_id: Mapped[str] = mapped_column(ForeignKey("semantic.analysis_subject.id"), nullable=False)
    question_node_id: Mapped[str] = mapped_column(ForeignKey("core.question_node.id"), nullable=False)
    payload_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)


class MetricDefinition(Base):
    __tablename__ = "metric_definition"
    __table_args__ = {"schema": "semantic"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    metric_key: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    display_name: Mapped[str] = mapped_column(Text, nullable=False)
    formula_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)


class AnalysisNode(Base):
    __tablename__ = "analysis_node"
    __table_args__ = {"schema": "semantic"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    node_type: Mapped[str] = mapped_column(String(64), nullable=False)
    natural_key: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    display_name: Mapped[str] = mapped_column(Text, nullable=False)
    payload_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    status: Mapped[str] = mapped_column(String(64), default="active", nullable=False)


class AnalysisEdge(Base):
    __tablename__ = "analysis_edge"
    __table_args__ = {"schema": "semantic"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    source_node_id: Mapped[str] = mapped_column(ForeignKey("semantic.analysis_node.id"), nullable=False)
    target_node_id: Mapped[str] = mapped_column(ForeignKey("semantic.analysis_node.id"), nullable=False)
    edge_type: Mapped[str] = mapped_column(String(64), nullable=False)
    weight: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    method: Mapped[str] = mapped_column(String(128), nullable=False)
    evidence_summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    payload_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
```

```python
# /Users/yr/ai/nps/src/nps_platform/models/ai.py
from datetime import datetime
from uuid import uuid4

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from nps_platform.db import Base


class ModelRegistry(Base):
    __tablename__ = "model_registry"
    __table_args__ = {"schema": "ai"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    provider: Mapped[str] = mapped_column(String(64), nullable=False)
    model_name: Mapped[str] = mapped_column(String(128), nullable=False)
    capability_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)


class PromptTemplate(Base):
    __tablename__ = "prompt_template"
    __table_args__ = {"schema": "ai"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    prompt_key: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    version: Mapped[str] = mapped_column(String(32), nullable=False)
    template_text: Mapped[str] = mapped_column(Text, nullable=False)
    output_schema_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)


class PipelineDefinition(Base):
    __tablename__ = "pipeline_definition"
    __table_args__ = {"schema": "ai"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    pipeline_key: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    display_name: Mapped[str] = mapped_column(Text, nullable=False)
    definition_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)


class PipelineNodeDefinition(Base):
    __tablename__ = "pipeline_node_definition"
    __table_args__ = {"schema": "ai"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    pipeline_id: Mapped[str] = mapped_column(ForeignKey("ai.pipeline_definition.id"), nullable=False)
    node_key: Mapped[str] = mapped_column(String(128), nullable=False)
    definition_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)


class PipelineRun(Base):
    __tablename__ = "pipeline_run"
    __table_args__ = {"schema": "ai"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    pipeline_id: Mapped[str] = mapped_column(ForeignKey("ai.pipeline_definition.id"), nullable=False)
    status: Mapped[str] = mapped_column(String(64), nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)


class PipelineNodeRun(Base):
    __tablename__ = "pipeline_node_run"
    __table_args__ = {"schema": "ai"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    pipeline_run_id: Mapped[str] = mapped_column(ForeignKey("ai.pipeline_run.id"), nullable=False)
    node_key: Mapped[str] = mapped_column(String(128), nullable=False)
    status: Mapped[str] = mapped_column(String(64), nullable=False)
    payload_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)


class LlmTask(Base):
    __tablename__ = "llm_task"
    __table_args__ = {"schema": "ai"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    pipeline_node_run_id: Mapped[str | None] = mapped_column(ForeignKey("ai.pipeline_node_run.id"))
    task_key: Mapped[str] = mapped_column(String(255), nullable=False)
    input_scope_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    prompt_template_id: Mapped[str | None] = mapped_column(ForeignKey("ai.prompt_template.id"))
    model_id: Mapped[str | None] = mapped_column(ForeignKey("ai.model_registry.id"))
    max_concurrency: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    batch_size: Mapped[int] = mapped_column(Integer, default=80, nullable=False)
    status: Mapped[str] = mapped_column(String(64), nullable=False)


class LlmRawOutput(Base):
    __tablename__ = "llm_raw_output"
    __table_args__ = {"schema": "ai"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    llm_task_id: Mapped[str] = mapped_column(ForeignKey("ai.llm_task.id"), nullable=False)
    raw_input_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    raw_output_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    latency_ms: Mapped[float] = mapped_column(Float, default=0, nullable=False)


class SemanticExtraction(Base):
    __tablename__ = "semantic_extraction"
    __table_args__ = {"schema": "ai"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    llm_raw_output_id: Mapped[str] = mapped_column(ForeignKey("ai.llm_raw_output.id"), nullable=False)
    answer_text_id: Mapped[str | None] = mapped_column(ForeignKey("core.answer_text.id"))
    extraction_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)


class PromptRevision(Base):
    __tablename__ = "prompt_revision"
    __table_args__ = {"schema": "ai"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    prompt_template_id: Mapped[str] = mapped_column(ForeignKey("ai.prompt_template.id"), nullable=False)
    revision_note: Mapped[str] = mapped_column(Text, nullable=False)
    payload_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)


class HumanOverride(Base):
    __tablename__ = "human_override"
    __table_args__ = {"schema": "ai"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    target_table: Mapped[str] = mapped_column(String(128), nullable=False)
    target_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    override_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
```

```python
# /Users/yr/ai/nps/src/nps_platform/models/analytics.py
from uuid import uuid4

from sqlalchemy import Float, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from nps_platform.db import Base


class MetricResult(Base):
    __tablename__ = "metric_result"
    __table_args__ = {"schema": "analytics"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    analysis_subject_id: Mapped[str] = mapped_column(ForeignKey("semantic.analysis_subject.id"), nullable=False)
    metric_key: Mapped[str] = mapped_column(String(128), nullable=False)
    value: Mapped[float] = mapped_column(Float, nullable=False)
    payload_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)


class SegmentComparisonResult(Base):
    __tablename__ = "segment_comparison_result"
    __table_args__ = {"schema": "analytics"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    analysis_subject_id: Mapped[str] = mapped_column(ForeignKey("semantic.analysis_subject.id"), nullable=False)
    segment_key: Mapped[str] = mapped_column(String(128), nullable=False)
    payload_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)


class DriverModelResult(Base):
    __tablename__ = "driver_model_result"
    __table_args__ = {"schema": "analytics"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    analysis_subject_id: Mapped[str] = mapped_column(ForeignKey("semantic.analysis_subject.id"), nullable=False)
    model_key: Mapped[str] = mapped_column(String(128), nullable=False)
    payload_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)


class CausalModelResult(Base):
    __tablename__ = "causal_model_result"
    __table_args__ = {"schema": "analytics"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    analysis_subject_id: Mapped[str] = mapped_column(ForeignKey("semantic.analysis_subject.id"), nullable=False)
    model_key: Mapped[str] = mapped_column(String(128), nullable=False)
    payload_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)


class ShapResult(Base):
    __tablename__ = "shap_result"
    __table_args__ = {"schema": "analytics"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    model_result_id: Mapped[str] = mapped_column(ForeignKey("analytics.driver_model_result.id"), nullable=False)
    payload_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)


class CollinearityDiagnostic(Base):
    __tablename__ = "collinearity_diagnostic"
    __table_args__ = {"schema": "analytics"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    analysis_subject_id: Mapped[str] = mapped_column(ForeignKey("semantic.analysis_subject.id"), nullable=False)
    payload_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)


class ThemeDriftResult(Base):
    __tablename__ = "theme_drift_result"
    __table_args__ = {"schema": "analytics"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    analysis_subject_id: Mapped[str] = mapped_column(ForeignKey("semantic.analysis_subject.id"), nullable=False)
    payload_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)


class EvidenceItem(Base):
    __tablename__ = "evidence_item"
    __table_args__ = {"schema": "analytics"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    analysis_subject_id: Mapped[str] = mapped_column(ForeignKey("semantic.analysis_subject.id"), nullable=False)
    evidence_type: Mapped[str] = mapped_column(String(64), nullable=False)
    support_status: Mapped[str] = mapped_column(String(64), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    payload_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)


class IssueCandidate(Base):
    __tablename__ = "issue_candidate"
    __table_args__ = {"schema": "analytics"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    analysis_subject_id: Mapped[str] = mapped_column(ForeignKey("semantic.analysis_subject.id"), nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    payload_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)


class IssueCard(Base):
    __tablename__ = "issue_card"
    __table_args__ = {"schema": "analytics"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    issue_candidate_id: Mapped[str] = mapped_column(ForeignKey("analytics.issue_candidate.id"), nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    card_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)


class IssueCardEvidence(Base):
    __tablename__ = "issue_card_evidence"
    __table_args__ = {"schema": "analytics"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    issue_card_id: Mapped[str] = mapped_column(ForeignKey("analytics.issue_card.id"), nullable=False)
    evidence_item_id: Mapped[str] = mapped_column(ForeignKey("analytics.evidence_item.id"), nullable=False)


class KpiDefinition(Base):
    __tablename__ = "kpi_definition"
    __table_args__ = {"schema": "analytics"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    kpi_key: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    display_name: Mapped[str] = mapped_column(Text, nullable=False)
    definition_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)


class KpiObservation(Base):
    __tablename__ = "kpi_observation"
    __table_args__ = {"schema": "analytics"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    kpi_id: Mapped[str] = mapped_column(ForeignKey("analytics.kpi_definition.id"), nullable=False)
    period_key: Mapped[str] = mapped_column(String(32), nullable=False)
    value: Mapped[float] = mapped_column(Float, nullable=False)
    payload_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
```

- [ ] **Step 8: Create Alembic configuration**

```ini
# /Users/yr/ai/nps/alembic.ini
[alembic]
script_location = alembic
prepend_sys_path = .
sqlalchemy.url = postgresql+psycopg://postgres:postgres@localhost:5432/nps

[loggers]
keys = root,sqlalchemy,alembic

[handlers]
keys = console

[formatters]
keys = generic

[logger_root]
level = WARN
handlers = console

[logger_sqlalchemy]
level = WARN
handlers =
qualname = sqlalchemy.engine

[logger_alembic]
level = INFO
handlers =
qualname = alembic

[handler_console]
class = StreamHandler
args = (sys.stderr,)
level = NOTSET
formatter = generic

[formatter_generic]
format = %(levelname)-5.5s [%(name)s] %(message)s
datefmt = %H:%M:%S
```

```python
# /Users/yr/ai/nps/alembic/env.py
from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from nps_platform.config import Settings
from nps_platform.db import Base
from nps_platform.models import ai, analytics, core, raw, semantic  # noqa: F401

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

settings = Settings()
config.set_main_option("sqlalchemy.url", settings.database_url)
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(url=settings.database_url, target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
```

- [ ] **Step 9: Create the initial migration**

```python
# /Users/yr/ai/nps/alembic/versions/20260515_0001_initial_nps_schema.py
"""initial nps schema

Revision ID: 20260515_0001
Revises:
Create Date: 2026-05-15
"""

from alembic import op

from nps_platform.db import Base
from nps_platform.models import ai, analytics, core, raw, semantic  # noqa: F401

revision = "20260515_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    for schema in ["raw", "core", "semantic", "ai", "analytics"]:
        op.execute(f"CREATE SCHEMA IF NOT EXISTS {schema}")
    Base.metadata.create_all(bind=op.get_bind())


def downgrade() -> None:
    Base.metadata.drop_all(bind=op.get_bind())
    for schema in ["analytics", "ai", "semantic", "core", "raw"]:
        op.execute(f"DROP SCHEMA IF EXISTS {schema} CASCADE")
```

- [ ] **Step 10: Run metadata tests**

Run:

```bash
pytest tests/test_db_metadata.py -q
```

Expected: PASS.

- [ ] **Step 11: Run migration against local PostgreSQL**

Run:

```bash
export DATABASE_URL="postgresql+psycopg://postgres:postgres@localhost:5432/nps"
alembic upgrade head
```

Expected: Alembic reports upgrade to `20260515_0001`. If connection fails, update `DATABASE_URL` with the local Docker PostgreSQL credentials.

- [ ] **Step 12: Verification checkpoint**

Run:

```bash
pytest tests/test_db_metadata.py -q
```

Expected: `1 passed`.

---

### Task 3: Excel Raw Importer

**Files:**
- Create: `/Users/yr/ai/nps/src/nps_platform/importers/__init__.py`
- Create: `/Users/yr/ai/nps/src/nps_platform/importers/excel_importer.py`
- Modify: `/Users/yr/ai/nps/src/nps_platform/cli.py`
- Test: `/Users/yr/ai/nps/tests/fixtures/make_excel_fixture.py`
- Test: `/Users/yr/ai/nps/tests/test_excel_importer.py`

- [ ] **Step 1: Write a tiny Excel fixture helper**

```python
# /Users/yr/ai/nps/tests/fixtures/make_excel_fixture.py
from pathlib import Path

import pandas as pd


def make_excel_fixture(path: Path) -> Path:
    df = pd.DataFrame(
        [
            {
                "SourceID": "s1",
                "车辆型号": "阿维塔12",
                "综合您的整体体验，您有多大可能推荐阿维塔？": 8,
                "您选择的【提升后增加推荐意愿】的方面有哪些？": "产品体验",
                "产品体验": 7,
                "您选择【产品体验】的原因": "续航补能",
                "您对“续航补能”是否满意？": 6,
                "您认为“续航补能”哪些方面让您不满意？": "高速续航打折，充电速度不稳定",
            },
            {
                "SourceID": "s2",
                "车辆型号": "阿维塔07",
                "综合您的整体体验，您有多大可能推荐阿维塔？": 10,
                "您选择的【提升后增加推荐意愿】的方面有哪些？": "",
                "产品体验": 10,
                "您选择【产品体验】的原因": "",
                "您对“续航补能”是否满意？": 9,
                "您认为“续航补能”哪些方面让您不满意？": "",
            },
        ]
    )
    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="4月总体")
    return path
```

- [ ] **Step 2: Write the failing importer test**

```python
# /Users/yr/ai/nps/tests/test_excel_importer.py
from pathlib import Path

from nps_platform.importers.excel_importer import inspect_workbook
from tests.fixtures.make_excel_fixture import make_excel_fixture


def test_inspect_workbook_reads_sheet_metadata(tmp_path):
    workbook = make_excel_fixture(tmp_path / "fixture.xlsx")
    result = inspect_workbook(Path(workbook))
    assert result.file_name == "fixture.xlsx"
    assert len(result.sheets) == 1
    sheet = result.sheets[0]
    assert sheet.sheet_name == "4月总体"
    assert sheet.row_count == 2
    assert sheet.column_count == 8
    assert sheet.columns[0].column_name == "SourceID"
```

- [ ] **Step 3: Run the test and verify it fails**

Run:

```bash
pytest tests/test_excel_importer.py -q
```

Expected: FAIL because the importer module does not exist.

- [ ] **Step 4: Implement workbook inspection**

```python
# /Users/yr/ai/nps/src/nps_platform/importers/__init__.py
__all__ = ["excel_importer"]
```

```python
# /Users/yr/ai/nps/src/nps_platform/importers/excel_importer.py
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd


@dataclass(frozen=True)
class ColumnProfile:
    column_index: int
    column_name: str
    inferred_type: str
    sample_values: list[Any]


@dataclass(frozen=True)
class SheetProfile:
    sheet_name: str
    row_count: int
    column_count: int
    sheet_sha256: str
    columns: list[ColumnProfile]
    rows: list[dict[str, Any]]


@dataclass(frozen=True)
class WorkbookProfile:
    file_name: str
    file_path: str
    file_sha256: str
    sheets: list[SheetProfile]


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _clean_value(value: Any) -> Any:
    if pd.isna(value):
        return None
    if hasattr(value, "item"):
        return value.item()
    return value


def _infer_type(series: pd.Series) -> str:
    non_null = series.dropna()
    if non_null.empty:
        return "empty"
    numeric = pd.to_numeric(non_null, errors="coerce")
    if numeric.notna().mean() >= 0.95:
        return "number"
    if non_null.astype(str).str.len().median() >= 20:
        return "text"
    return "category"


def inspect_workbook(path: Path) -> WorkbookProfile:
    file_bytes = path.read_bytes()
    xls = pd.ExcelFile(path)
    sheets: list[SheetProfile] = []
    for sheet_name in xls.sheet_names:
        df = pd.read_excel(path, sheet_name=sheet_name, dtype=object)
        columns = []
        for idx, column in enumerate(df.columns):
            series = df[column]
            samples = [_clean_value(v) for v in series.dropna().head(5).tolist()]
            columns.append(
                ColumnProfile(
                    column_index=idx,
                    column_name=str(column),
                    inferred_type=_infer_type(series),
                    sample_values=samples,
                )
            )
        rows = [
            {str(key): _clean_value(value) for key, value in row.items()}
            for row in df.to_dict(orient="records")
        ]
        sheet_digest = _sha256_bytes(pd.util.hash_pandas_object(df.fillna(""), index=True).values.tobytes())
        sheets.append(
            SheetProfile(
                sheet_name=sheet_name,
                row_count=int(df.shape[0]),
                column_count=int(df.shape[1]),
                sheet_sha256=sheet_digest,
                columns=columns,
                rows=rows,
            )
        )
    return WorkbookProfile(
        file_name=path.name,
        file_path=str(path),
        file_sha256=_sha256_bytes(file_bytes),
        sheets=sheets,
    )
```

- [ ] **Step 5: Add a CLI command for inspection**

```python
# Append to /Users/yr/ai/nps/src/nps_platform/cli.py
from pathlib import Path

from nps_platform.importers.excel_importer import inspect_workbook


@app.command()
def inspect_excel(path: Path) -> None:
    profile = inspect_workbook(path)
    typer.echo(f"{profile.file_name}: {len(profile.sheets)} sheet(s)")
    for sheet in profile.sheets:
        typer.echo(f"- {sheet.sheet_name}: {sheet.row_count} rows x {sheet.column_count} columns")
```

- [ ] **Step 6: Run importer tests**

Run:

```bash
pytest tests/test_excel_importer.py -q
```

Expected: PASS.

- [ ] **Step 7: Inspect the real workbook**

Run:

```bash
nps inspect-excel "/Users/yr/ai/nps/NPS—VOC -4月 - PNPS.xlsx"
```

Expected output includes both `90天NPS源数据` and `4月总体`.

- [ ] **Step 8: Verification checkpoint**

Run:

```bash
pytest tests/test_excel_importer.py -q
```

Expected: `1 passed`.

---

### Task 4: Question Structure Rule Inference

**Files:**
- Create: `/Users/yr/ai/nps/src/nps_platform/inference/__init__.py`
- Create: `/Users/yr/ai/nps/src/nps_platform/inference/question_rules.py`
- Test: `/Users/yr/ai/nps/tests/test_question_rules.py`

- [ ] **Step 1: Write failing rule tests**

```python
# /Users/yr/ai/nps/tests/test_question_rules.py
from nps_platform.inference.question_rules import infer_question_profile


def test_infers_overall_recommend_score():
    profile = infer_question_profile("综合您的整体体验，您有多大可能推荐阿维塔？", [0, 7, 8, 9, 10])
    assert profile.module == "总体"
    assert profile.question_type == "score"
    assert profile.is_score is True
    assert profile.display_name == "总体体验评分"


def test_infers_endurance_open_text():
    profile = infer_question_profile("您认为“续航补能”哪些方面让您不满意？", ["续航短", "充电慢"])
    assert profile.module == "产品体验"
    assert profile.question_type == "open_text"
    assert profile.is_open_text is True
    assert profile.display_name == "续航补能不满意原因"
```

- [ ] **Step 2: Run the tests and verify they fail**

Run:

```bash
pytest tests/test_question_rules.py -q
```

Expected: FAIL because `question_rules.py` does not exist.

- [ ] **Step 3: Implement deterministic question rules**

```python
# /Users/yr/ai/nps/src/nps_platform/inference/__init__.py
__all__ = ["question_rules", "survey_builder", "path_templates"]
```

```python
# /Users/yr/ai/nps/src/nps_platform/inference/question_rules.py
from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class QuestionProfile:
    source_column: str
    display_name: str
    module: str
    question_type: str
    is_score: bool
    is_open_text: bool
    confidence: float
    evidence: dict[str, Any]


MODULE_KEYWORDS = {
    "总体": ["整体体验", "推荐阿维塔", "推荐原因", "总体"],
    "产品体验": ["产品体验", "续航补能", "智能空间", "辅助驾驶", "驾驶体验", "空间舒适", "健康安全", "内外饰", "造型设计"],
    "销售服务": ["销售", "购车"],
    "交付服务": ["交付", "交车"],
    "售后服务": ["售后", "维保"],
    "品牌形象": ["品牌"],
}


def _module_for(column_name: str) -> str:
    for module, keywords in MODULE_KEYWORDS.items():
        if any(keyword in column_name for keyword in keywords):
            return module
    return "其他"


def _is_score_values(values: list[Any]) -> bool:
    cleaned = [v for v in values if v is not None and str(v).strip() != ""]
    if not cleaned:
        return False
    numeric = []
    for value in cleaned:
        try:
            numeric.append(float(value))
        except (TypeError, ValueError):
            return False
    return all(0 <= value <= 10 and value == int(value) for value in numeric)


def _display_name(column_name: str) -> str:
    if "有多大可能推荐阿维塔" in column_name:
        return "总体体验评分"
    if "提升后增加推荐意愿" in column_name:
        return "总体改进方向"
    if column_name == "产品体验":
        return "产品体验评分"
    if "选择【产品体验】的原因" in column_name:
        return "产品体验改进方向"
    if "续航补能" in column_name and "是否满意" in column_name:
        return "续航补能评分"
    if "续航补能" in column_name and "不满意" in column_name:
        return "续航补能不满意原因"
    if "请填写您给出该分数的原因" in column_name:
        return "总体推荐原因"
    return column_name


def infer_question_profile(column_name: str, sample_values: list[Any]) -> QuestionProfile:
    is_score = _is_score_values(sample_values) or "是否满意" in column_name or column_name in {
        "销售服务",
        "交付服务",
        "售后服务",
        "售后服务_1",
        "品牌形象",
        "产品体验",
    }
    is_open_text = "开放题" in column_name or "哪些方面让您不满意" in column_name or "主观反馈" in column_name
    if is_score:
        question_type = "score"
    elif is_open_text:
        question_type = "open_text"
    elif "原因" in column_name or "方面" in column_name or "选择" in column_name:
        question_type = "choice"
    else:
        question_type = "attribute"
    return QuestionProfile(
        source_column=column_name,
        display_name=_display_name(column_name),
        module=_module_for(column_name),
        question_type=question_type,
        is_score=is_score,
        is_open_text=is_open_text,
        confidence=0.85,
        evidence={"rule": "keyword_and_value_distribution", "sample_values": sample_values[:5]},
    )
```

- [ ] **Step 4: Run rule tests**

Run:

```bash
pytest tests/test_question_rules.py -q
```

Expected: PASS.

- [ ] **Step 5: Verification checkpoint**

Run:

```bash
pytest tests/test_question_rules.py -q
```

Expected: `2 passed`.

---

### Task 5: Survey Builder And Endurance Path

**Files:**
- Create: `/Users/yr/ai/nps/src/nps_platform/inference/path_templates.py`
- Create: `/Users/yr/ai/nps/src/nps_platform/inference/survey_builder.py`
- Test: `/Users/yr/ai/nps/tests/test_survey_builder.py`

- [ ] **Step 1: Write the failing survey builder test**

```python
# /Users/yr/ai/nps/tests/test_survey_builder.py
from nps_platform.importers.excel_importer import inspect_workbook
from nps_platform.inference.survey_builder import build_survey_structure
from tests.fixtures.make_excel_fixture import make_excel_fixture


def test_builds_endurance_path_from_fixture(tmp_path):
    workbook = inspect_workbook(make_excel_fixture(tmp_path / "fixture.xlsx"))
    sheet = workbook.sheets[0]
    structure = build_survey_structure(sheet, period_key="2026-04")
    path_names = [node.display_name for node in structure.endurance_path]
    assert path_names == [
        "总体体验评分",
        "总体改进方向",
        "产品体验评分",
        "产品体验改进方向",
        "续航补能评分",
        "续航补能不满意原因",
    ]
    assert any(edge.edge_type == "branch_condition" for edge in structure.edges)
```

- [ ] **Step 2: Run the test and verify it fails**

Run:

```bash
pytest tests/test_survey_builder.py -q
```

Expected: FAIL because `survey_builder.py` does not exist.

- [ ] **Step 3: Define path templates**

```python
# /Users/yr/ai/nps/src/nps_platform/inference/path_templates.py
ENDURANCE_PATH_NAMES = [
    "总体体验评分",
    "总体改进方向",
    "产品体验评分",
    "产品体验改进方向",
    "续航补能评分",
    "续航补能不满意原因",
]

ENDURANCE_EDGE_CONDITIONS = {
    ("总体体验评分", "总体改进方向"): {"score_range": [0, 8]},
    ("总体改进方向", "产品体验评分"): {"choice_contains": "产品体验"},
    ("产品体验评分", "产品体验改进方向"): {"score_range": [0, 8]},
    ("产品体验改进方向", "续航补能评分"): {"choice_contains": "续航补能"},
    ("续航补能评分", "续航补能不满意原因"): {"score_range": [0, 8]},
}
```

- [ ] **Step 4: Implement survey builder**

```python
# /Users/yr/ai/nps/src/nps_platform/inference/survey_builder.py
from __future__ import annotations

from dataclasses import dataclass

from nps_platform.importers.excel_importer import SheetProfile
from nps_platform.inference.path_templates import ENDURANCE_EDGE_CONDITIONS, ENDURANCE_PATH_NAMES
from nps_platform.inference.question_rules import QuestionProfile, infer_question_profile


@dataclass(frozen=True)
class InferredEdge:
    source_display_name: str
    target_display_name: str
    edge_type: str
    condition: dict
    confidence: float


@dataclass(frozen=True)
class SurveyStructure:
    period_key: str
    sheet_name: str
    nodes: list[QuestionProfile]
    edges: list[InferredEdge]
    endurance_path: list[QuestionProfile]


def build_survey_structure(sheet: SheetProfile, period_key: str) -> SurveyStructure:
    nodes = [
        infer_question_profile(column.column_name, column.sample_values)
        for column in sheet.columns
    ]
    by_name = {node.display_name: node for node in nodes}
    edges: list[InferredEdge] = []
    endurance_path = [by_name[name] for name in ENDURANCE_PATH_NAMES if name in by_name]
    for source, target in zip(ENDURANCE_PATH_NAMES, ENDURANCE_PATH_NAMES[1:]):
        if source in by_name and target in by_name:
            edges.append(
                InferredEdge(
                    source_display_name=source,
                    target_display_name=target,
                    edge_type="branch_condition",
                    condition=ENDURANCE_EDGE_CONDITIONS.get((source, target), {}),
                    confidence=0.9,
                )
            )
    return SurveyStructure(
        period_key=period_key,
        sheet_name=sheet.sheet_name,
        nodes=nodes,
        edges=edges,
        endurance_path=endurance_path,
    )
```

- [ ] **Step 5: Run survey builder tests**

Run:

```bash
pytest tests/test_survey_builder.py -q
```

Expected: PASS.

- [ ] **Step 6: Verification checkpoint**

Run:

```bash
pytest tests/test_survey_builder.py -q
```

Expected: `1 passed`.

---

### Task 6: Metric And Evidence Tools

**Files:**
- Create: `/Users/yr/ai/nps/src/nps_platform/analysis/__init__.py`
- Create: `/Users/yr/ai/nps/src/nps_platform/analysis/metrics.py`
- Create: `/Users/yr/ai/nps/src/nps_platform/analysis/evidence.py`
- Create: `/Users/yr/ai/nps/src/nps_platform/analysis/issue_cards.py`
- Test: `/Users/yr/ai/nps/tests/test_metrics.py`
- Test: `/Users/yr/ai/nps/tests/test_evidence_issue_cards.py`

- [ ] **Step 1: Write metric tests**

```python
# /Users/yr/ai/nps/tests/test_metrics.py
import pandas as pd

from nps_platform.analysis.metrics import score_metrics


def test_score_metrics_calculates_nps_like_and_low_rate():
    result = score_metrics(pd.Series([10, 9, 8, 6, 5]))
    assert result["n"] == 5
    assert result["promoter_count"] == 2
    assert result["detractor_count"] == 2
    assert result["nps_like"] == 0.0
    assert result["low_rate_0_8"] == 0.6
```

- [ ] **Step 2: Write evidence and issue card tests**

```python
# /Users/yr/ai/nps/tests/test_evidence_issue_cards.py
from nps_platform.analysis.evidence import synthesize_evidence
from nps_platform.analysis.issue_cards import build_issue_card


def test_issue_card_contains_actionability_fields():
    evidence = synthesize_evidence(
        subject="续航补能",
        metric_summary={"low_rate_0_8": 0.62, "mean": 6.1},
        semantic_summary={"themes": ["高速续航衰减", "充电速度不稳定"], "severity": "high"},
    )
    card = build_issue_card("续航补能体验短板", "产品体验", evidence)
    assert card["title"] == "续航补能体验短板"
    assert "影响人群" in card
    assert "建议动作" in card
    assert "验证指标" in card
    assert card["证据链"][0]["evidence_type"] == "metric"
```

- [ ] **Step 3: Run tests and verify they fail**

Run:

```bash
pytest tests/test_metrics.py tests/test_evidence_issue_cards.py -q
```

Expected: FAIL because analysis modules do not exist.

- [ ] **Step 4: Implement metric calculation**

```python
# /Users/yr/ai/nps/src/nps_platform/analysis/__init__.py
__all__ = ["metrics", "evidence", "issue_cards"]
```

```python
# /Users/yr/ai/nps/src/nps_platform/analysis/metrics.py
from __future__ import annotations

import pandas as pd


def score_metrics(series: pd.Series) -> dict:
    numeric = pd.to_numeric(series, errors="coerce").dropna()
    n = int(numeric.shape[0])
    if n == 0:
        return {
            "n": 0,
            "mean": None,
            "promoter_count": 0,
            "passive_count": 0,
            "detractor_count": 0,
            "nps_like": None,
            "low_rate_0_8": None,
        }
    promoter = int((numeric >= 9).sum())
    passive = int(((numeric >= 7) & (numeric <= 8)).sum())
    detractor = int((numeric <= 6).sum())
    return {
        "n": n,
        "mean": float(numeric.mean()),
        "promoter_count": promoter,
        "passive_count": passive,
        "detractor_count": detractor,
        "nps_like": (promoter - detractor) / n,
        "low_rate_0_8": float((numeric <= 8).mean()),
    }
```

- [ ] **Step 5: Implement evidence and issue card generation**

```python
# /Users/yr/ai/nps/src/nps_platform/analysis/evidence.py
from __future__ import annotations


def synthesize_evidence(subject: str, metric_summary: dict, semantic_summary: dict) -> list[dict]:
    metric_support = "支持" if metric_summary.get("low_rate_0_8", 0) >= 0.5 else "部分支持"
    semantic_support = "支持" if semantic_summary.get("themes") else "待验证"
    return [
        {
            "evidence_type": "metric",
            "support_status": metric_support,
            "summary": f"{subject}低分率为{metric_summary.get('low_rate_0_8')}, 均值为{metric_summary.get('mean')}",
            "payload": metric_summary,
        },
        {
            "evidence_type": "llm_semantic",
            "support_status": semantic_support,
            "summary": f"{subject}主观反馈主题包括：{'、'.join(semantic_summary.get('themes', []))}",
            "payload": semantic_summary,
        },
    ]
```

```python
# /Users/yr/ai/nps/src/nps_platform/analysis/issue_cards.py
from __future__ import annotations


def build_issue_card(title: str, module: str, evidence: list[dict]) -> dict:
    return {
        "title": title,
        "所属模块": module,
        "问题定义": f"{module}中出现「{title}」相关负向体验信号。",
        "影响人群": "选择相关改进方向且评分为0-8分的用户",
        "影响范围": "以当前分析月份和触达该题目的样本为准",
        "证据链": evidence,
        "可能机制": "评分低、选项集中和主观反馈主题共同指向具体体验短板。",
        "建议动作": [
            "按车型和用车场景复核问题集中度",
            "抽取高严重度原声复盘具体触点",
            "建立下月同口径指标观察变化",
        ],
        "验证指标": ["低分率0-8", "主题占比", "总体推荐均值", "产品体验均值"],
        "风险/置信度": "MVP阶段以统计和语义证据联合判断，因果结论需在样本和混杂变量充分后确认",
        "样例原声": [],
        "适用专业域": ["产品体验", "补能体验", "用户研究"],
    }
```

- [ ] **Step 6: Run analysis tests**

Run:

```bash
pytest tests/test_metrics.py tests/test_evidence_issue_cards.py -q
```

Expected: PASS.

- [ ] **Step 7: Verification checkpoint**

Run:

```bash
pytest tests/test_metrics.py tests/test_evidence_issue_cards.py -q
```

Expected: `2 passed`.

---

### Task 7: LLM Harness Interface With Fake Provider

**Files:**
- Create: `/Users/yr/ai/nps/src/nps_platform/schemas/__init__.py`
- Create: `/Users/yr/ai/nps/src/nps_platform/schemas/llm.py`
- Create: `/Users/yr/ai/nps/src/nps_platform/llm/__init__.py`
- Create: `/Users/yr/ai/nps/src/nps_platform/llm/providers.py`
- Create: `/Users/yr/ai/nps/src/nps_platform/llm/prompts.py`
- Create: `/Users/yr/ai/nps/src/nps_platform/llm/semantic_tasks.py`
- Test: `/Users/yr/ai/nps/tests/test_llm_harness.py`

- [ ] **Step 1: Write failing LLM Harness tests**

```python
# /Users/yr/ai/nps/tests/test_llm_harness.py
from nps_platform.llm.providers import FakeLlmProvider
from nps_platform.llm.semantic_tasks import build_subjective_question_task


def test_fake_provider_returns_structured_semantics():
    task = build_subjective_question_task(
        period_key="2026-04",
        sheet_name="4月总体",
        question_name="续航补能不满意原因",
        texts=["高速续航打折，充电速度不稳定"],
    )
    output = FakeLlmProvider().run(task)
    assert output.items[0].theme == "续航补能"
    assert output.items[0].subtheme in {"高速续航衰减", "补能效率"}
    assert output.model_id == "fake-rule-provider"
```

- [ ] **Step 2: Run the test and verify it fails**

Run:

```bash
pytest tests/test_llm_harness.py -q
```

Expected: FAIL because LLM modules do not exist.

- [ ] **Step 3: Define LLM schemas**

```python
# /Users/yr/ai/nps/src/nps_platform/schemas/__init__.py
__all__ = ["llm", "api"]
```

```python
# /Users/yr/ai/nps/src/nps_platform/schemas/llm.py
from __future__ import annotations

from pydantic import BaseModel, Field


class LlmTaskInput(BaseModel):
    task_key: str
    period_key: str
    sheet_name: str
    question_name: str
    texts: list[str]
    prompt_template: str
    model_params: dict = Field(default_factory=dict)


class SemanticItem(BaseModel):
    text: str
    theme: str
    subtheme: str
    affected_object: str
    journey_stage: str
    sentiment: str
    severity: str
    user_need: str
    evidence_span: str
    suggested_action_seed: str
    confidence: float
    taxonomy_status: str


class LlmSemanticOutput(BaseModel):
    model_id: str
    prompt_version: str
    run_id: str
    items: list[SemanticItem]
```

- [ ] **Step 4: Implement prompt and task builder**

```python
# /Users/yr/ai/nps/src/nps_platform/llm/__init__.py
__all__ = ["providers", "prompts", "semantic_tasks"]
```

```python
# /Users/yr/ai/nps/src/nps_platform/llm/prompts.py
SUBJECTIVE_SEMANTIC_PROMPT_V1 = """
你是汽车行业NPS主观反馈分析专家。
请将输入文本转成结构化语义结果，字段包括theme、subtheme、affected_object、journey_stage、sentiment、severity、user_need、evidence_span、suggested_action_seed、confidence、taxonomy_status。
必须保留证据片段，不要输出空泛战略建议。
"""
```

```python
# /Users/yr/ai/nps/src/nps_platform/llm/semantic_tasks.py
from __future__ import annotations

from nps_platform.llm.prompts import SUBJECTIVE_SEMANTIC_PROMPT_V1
from nps_platform.schemas.llm import LlmTaskInput


def build_subjective_question_task(
    period_key: str,
    sheet_name: str,
    question_name: str,
    texts: list[str],
) -> LlmTaskInput:
    return LlmTaskInput(
        task_key=f"{period_key}:{sheet_name}:{question_name}",
        period_key=period_key,
        sheet_name=sheet_name,
        question_name=question_name,
        texts=texts,
        prompt_template=SUBJECTIVE_SEMANTIC_PROMPT_V1,
        model_params={"temperature": 0, "max_concurrency": 2, "batch_size": 80},
    )
```

- [ ] **Step 5: Implement fake provider**

```python
# /Users/yr/ai/nps/src/nps_platform/llm/providers.py
from __future__ import annotations

from uuid import uuid4

from nps_platform.schemas.llm import LlmSemanticOutput, LlmTaskInput, SemanticItem


class FakeLlmProvider:
    model_id = "fake-rule-provider"

    def run(self, task: LlmTaskInput) -> LlmSemanticOutput:
        items = []
        for text in task.texts:
            if "高速" in text or "续航" in text:
                subtheme = "高速续航衰减"
                affected_object = "电池续航"
            elif "充电" in text:
                subtheme = "补能效率"
                affected_object = "充电体验"
            else:
                subtheme = "其他续航补能问题"
                affected_object = "续航补能"
            items.append(
                SemanticItem(
                    text=text,
                    theme="续航补能",
                    subtheme=subtheme,
                    affected_object=affected_object,
                    journey_stage="日常用车/长途补能",
                    sentiment="negative",
                    severity="high" if "不稳定" in text or "打折" in text else "medium",
                    user_need="获得稳定、可信、可预期的续航与补能体验",
                    evidence_span=text[:80],
                    suggested_action_seed="按车型、场景和温度复核续航表现，并核查充电速度波动原因",
                    confidence=0.8,
                    taxonomy_status="existing",
                )
            )
        return LlmSemanticOutput(
            model_id=self.model_id,
            prompt_version="subjective_semantic_v1",
            run_id=str(uuid4()),
            items=items,
        )
```

- [ ] **Step 6: Run LLM Harness tests**

Run:

```bash
pytest tests/test_llm_harness.py -q
```

Expected: PASS.

- [ ] **Step 7: Verification checkpoint**

Run:

```bash
pytest tests/test_llm_harness.py -q
```

Expected: `1 passed`.

---

### Task 8: Endurance Analysis Pipeline

**Files:**
- Create: `/Users/yr/ai/nps/src/nps_platform/analysis/pipeline.py`
- Create: `/Users/yr/ai/nps/src/nps_platform/analysis/segments.py`
- Create: `/Users/yr/ai/nps/src/nps_platform/analysis/cooccurrence.py`
- Create: `/Users/yr/ai/nps/src/nps_platform/analysis/drivers.py`
- Test: `/Users/yr/ai/nps/tests/test_endurance_pipeline.py`

- [ ] **Step 1: Write the failing pipeline test**

```python
# /Users/yr/ai/nps/tests/test_endurance_pipeline.py
import pandas as pd

from nps_platform.analysis.pipeline import run_endurance_vertical_slice


def test_endurance_pipeline_returns_evidence_and_issue_card():
    df = pd.DataFrame(
        [
            {
                "车辆型号": "阿维塔12",
                "综合您的整体体验，您有多大可能推荐阿维塔？": 7,
                "产品体验": 6,
                "您选择【产品体验】的原因": "续航补能",
                "您对“续航补能”是否满意？": 5,
                "您认为“续航补能”哪些方面让您不满意？": "高速续航打折，充电速度不稳定",
            },
            {
                "车辆型号": "阿维塔12",
                "综合您的整体体验，您有多大可能推荐阿维塔？": 10,
                "产品体验": 9,
                "您选择【产品体验】的原因": "",
                "您对“续航补能”是否满意？": 9,
                "您认为“续航补能”哪些方面让您不满意？": "",
            },
        ]
    )
    result = run_endurance_vertical_slice(df, period_key="2026-04")
    assert result["subject"] == "续航补能"
    assert result["metrics"]["n"] == 2
    assert result["issue_card"]["title"] == "续航补能体验短板"
    assert result["evidence_matrix"][0]["evidence_type"] == "metric"
```

- [ ] **Step 2: Run the test and verify it fails**

Run:

```bash
pytest tests/test_endurance_pipeline.py -q
```

Expected: FAIL because `analysis.pipeline` does not exist.

- [ ] **Step 3: Add supporting analysis modules**

```python
# /Users/yr/ai/nps/src/nps_platform/analysis/segments.py
from __future__ import annotations

import pandas as pd


def segment_mean(df: pd.DataFrame, segment_col: str, score_col: str) -> dict:
    if segment_col not in df.columns or score_col not in df.columns:
        return {}
    grouped = df.groupby(segment_col)[score_col].mean(numeric_only=True)
    return {str(key): float(value) for key, value in grouped.dropna().items()}
```

```python
# /Users/yr/ai/nps/src/nps_platform/analysis/cooccurrence.py
from __future__ import annotations

from collections import Counter

import pandas as pd


def choice_counts(series: pd.Series, separator: str = ",") -> dict[str, int]:
    counts: Counter[str] = Counter()
    for value in series.dropna():
        text = str(value).strip()
        if not text:
            continue
        parts = [part.strip() for part in text.split(separator) if part.strip()]
        if not parts:
            parts = [text]
        counts.update(parts)
    return dict(counts)
```

```python
# /Users/yr/ai/nps/src/nps_platform/analysis/drivers.py
from __future__ import annotations

import pandas as pd


def simple_correlation(df: pd.DataFrame, x_col: str, y_col: str) -> dict:
    if x_col not in df.columns or y_col not in df.columns:
        return {"method": "pearson", "correlation": None, "n": 0}
    pair = df[[x_col, y_col]].apply(pd.to_numeric, errors="coerce").dropna()
    if pair.shape[0] < 2:
        return {"method": "pearson", "correlation": None, "n": int(pair.shape[0])}
    return {"method": "pearson", "correlation": float(pair[x_col].corr(pair[y_col])), "n": int(pair.shape[0])}
```

- [ ] **Step 4: Implement endurance vertical slice pipeline**

```python
# /Users/yr/ai/nps/src/nps_platform/analysis/pipeline.py
from __future__ import annotations

import pandas as pd

from nps_platform.analysis.drivers import simple_correlation
from nps_platform.analysis.evidence import synthesize_evidence
from nps_platform.analysis.issue_cards import build_issue_card
from nps_platform.analysis.metrics import score_metrics
from nps_platform.llm.providers import FakeLlmProvider
from nps_platform.llm.semantic_tasks import build_subjective_question_task

OVERALL_COL = "综合您的整体体验，您有多大可能推荐阿维塔？"
PRODUCT_COL = "产品体验"
ENDURANCE_SCORE_COL = "您对“续航补能”是否满意？"
ENDURANCE_TEXT_COL = "您认为“续航补能”哪些方面让您不满意？"


def run_endurance_vertical_slice(df: pd.DataFrame, period_key: str) -> dict:
    metrics = score_metrics(df[ENDURANCE_SCORE_COL])
    texts = [str(v).strip() for v in df.get(ENDURANCE_TEXT_COL, pd.Series(dtype=object)).dropna() if str(v).strip()]
    task = build_subjective_question_task(
        period_key=period_key,
        sheet_name="4月总体",
        question_name="续航补能不满意原因",
        texts=texts,
    )
    llm_output = FakeLlmProvider().run(task) if texts else None
    themes = sorted({item.subtheme for item in llm_output.items}) if llm_output else []
    semantic_summary = {"themes": themes, "severity": "high" if themes else "unknown"}
    evidence = synthesize_evidence("续航补能", metrics, semantic_summary)
    evidence.append(
        {
            "evidence_type": "driver",
            "support_status": "支持",
            "summary": "续航补能评分与总体推荐、产品体验评分的相关性用于衡量贡献方向。",
            "payload": {
                "overall": simple_correlation(df, ENDURANCE_SCORE_COL, OVERALL_COL),
                "product": simple_correlation(df, ENDURANCE_SCORE_COL, PRODUCT_COL),
            },
        }
    )
    issue_card = build_issue_card("续航补能体验短板", "产品体验", evidence)
    if llm_output:
        issue_card["样例原声"] = [item.evidence_span for item in llm_output.items[:3]]
    return {
        "period_key": period_key,
        "subject": "续航补能",
        "metrics": metrics,
        "llm": llm_output.model_dump() if llm_output else None,
        "evidence_matrix": evidence,
        "issue_card": issue_card,
    }
```

- [ ] **Step 5: Run pipeline tests**

Run:

```bash
pytest tests/test_endurance_pipeline.py -q
```

Expected: PASS.

- [ ] **Step 6: Verification checkpoint**

Run:

```bash
pytest tests/test_endurance_pipeline.py -q
```

Expected: `1 passed`.

---

### Task 9: FastAPI Endpoints

**Files:**
- Create: `/Users/yr/ai/nps/src/nps_platform/schemas/api.py`
- Create: `/Users/yr/ai/nps/src/nps_platform/api/__init__.py`
- Create: `/Users/yr/ai/nps/src/nps_platform/api/app.py`
- Create: `/Users/yr/ai/nps/src/nps_platform/api/routes_survey.py`
- Create: `/Users/yr/ai/nps/src/nps_platform/api/routes_analysis.py`
- Create: `/Users/yr/ai/nps/src/nps_platform/api/routes_ai.py`
- Modify: `/Users/yr/ai/nps/src/nps_platform/cli.py`
- Test: `/Users/yr/ai/nps/tests/test_api_smoke.py`

- [ ] **Step 1: Write failing API smoke test**

```python
# /Users/yr/ai/nps/tests/test_api_smoke.py
from fastapi.testclient import TestClient

from nps_platform.api.app import create_app


def test_health_endpoint():
    client = TestClient(create_app())
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_endurance_demo_endpoint():
    client = TestClient(create_app())
    response = client.get("/analysis/demo/endurance")
    assert response.status_code == 200
    body = response.json()
    assert body["subject"] == "续航补能"
    assert body["issue_card"]["title"] == "续航补能体验短板"
```

- [ ] **Step 2: Run the test and verify it fails**

Run:

```bash
pytest tests/test_api_smoke.py -q
```

Expected: FAIL because API modules do not exist.

- [ ] **Step 3: Create API schemas and app**

```python
# /Users/yr/ai/nps/src/nps_platform/schemas/api.py
from __future__ import annotations

from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
```

```python
# /Users/yr/ai/nps/src/nps_platform/api/__init__.py
__all__ = ["app", "routes_analysis", "routes_ai", "routes_survey"]
```

```python
# /Users/yr/ai/nps/src/nps_platform/api/app.py
from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from nps_platform.api.routes_analysis import router as analysis_router
from nps_platform.api.routes_ai import router as ai_router
from nps_platform.api.routes_survey import router as survey_router


def create_app() -> FastAPI:
    app = FastAPI(title="AI Native NPS Platform", version="0.1.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok"}

    app.include_router(survey_router)
    app.include_router(analysis_router)
    app.include_router(ai_router)
    return app


app = create_app()
```

- [ ] **Step 4: Create survey, analysis, and AI routes**

```python
# /Users/yr/ai/nps/src/nps_platform/api/routes_survey.py
from __future__ import annotations

from fastapi import APIRouter

router = APIRouter(prefix="/survey", tags=["survey"])


@router.get("/demo/path")
def demo_survey_path() -> dict:
    return {
        "nodes": [
            {"id": "overall_score", "label": "总体体验评分"},
            {"id": "overall_improve", "label": "总体改进方向"},
            {"id": "product_score", "label": "产品体验评分"},
            {"id": "product_improve", "label": "产品体验改进方向"},
            {"id": "endurance_score", "label": "续航补能评分"},
            {"id": "endurance_reason", "label": "续航补能不满意原因"},
        ],
        "edges": [
            {"source": "overall_score", "target": "overall_improve", "label": "0-8"},
            {"source": "overall_improve", "target": "product_score", "label": "选择 产品体验"},
            {"source": "product_score", "target": "product_improve", "label": "0-8"},
            {"source": "product_improve", "target": "endurance_score", "label": "选择 续航补能"},
            {"source": "endurance_score", "target": "endurance_reason", "label": "0-8"},
        ],
    }
```

```python
# /Users/yr/ai/nps/src/nps_platform/api/routes_analysis.py
from __future__ import annotations

import pandas as pd
from fastapi import APIRouter

from nps_platform.analysis.pipeline import run_endurance_vertical_slice

router = APIRouter(prefix="/analysis", tags=["analysis"])


@router.get("/demo/endurance")
def endurance_demo() -> dict:
    df = pd.DataFrame(
        [
            {
                "车辆型号": "阿维塔12",
                "综合您的整体体验，您有多大可能推荐阿维塔？": 7,
                "产品体验": 6,
                "您选择【产品体验】的原因": "续航补能",
                "您对“续航补能”是否满意？": 5,
                "您认为“续航补能”哪些方面让您不满意？": "高速续航打折，充电速度不稳定",
            },
            {
                "车辆型号": "阿维塔07",
                "综合您的整体体验，您有多大可能推荐阿维塔？": 10,
                "产品体验": 9,
                "您选择【产品体验】的原因": "",
                "您对“续航补能”是否满意？": 9,
                "您认为“续航补能”哪些方面让您不满意？": "",
            },
        ]
    )
    return run_endurance_vertical_slice(df, period_key="2026-04")
```

```python
# /Users/yr/ai/nps/src/nps_platform/api/routes_ai.py
from __future__ import annotations

from fastapi import APIRouter

router = APIRouter(prefix="/ai", tags=["ai"])


@router.get("/demo/harness")
def demo_harness() -> dict:
    return {
        "llm_unit": "月份 × sheet/问卷版本 × 主观题 × 可选分群",
        "default_provider": "fake",
        "transparent_fields": [
            "prompt_template",
            "final_prompt",
            "model",
            "parameters",
            "concurrency",
            "batch_size",
            "input_scope",
            "raw_output",
            "parsed_output",
        ],
    }
```

- [ ] **Step 5: Add a CLI command to run the API**

```python
# Append to /Users/yr/ai/nps/src/nps_platform/cli.py

@app.command()
def serve(host: str = "127.0.0.1", port: int = 8000) -> None:
    import uvicorn

    uvicorn.run("nps_platform.api.app:app", host=host, port=port, reload=True)
```

- [ ] **Step 6: Run API tests**

Run:

```bash
pytest tests/test_api_smoke.py -q
```

Expected: PASS.

- [ ] **Step 7: Start the API locally**

Run:

```bash
nps serve --host 127.0.0.1 --port 8000
```

Expected: Uvicorn starts and `http://127.0.0.1:8000/health` returns `{"status":"ok"}`.

- [ ] **Step 8: Verification checkpoint**

Run:

```bash
pytest tests/test_api_smoke.py -q
```

Expected: `2 passed`.

---

### Task 10: Frontend Workbench MVP

**Files:**
- Create: `/Users/yr/ai/nps/frontend/package.json`
- Create: `/Users/yr/ai/nps/frontend/index.html`
- Create: `/Users/yr/ai/nps/frontend/src/main.tsx`
- Create: `/Users/yr/ai/nps/frontend/src/api.ts`
- Create: `/Users/yr/ai/nps/frontend/src/App.tsx`
- Create: `/Users/yr/ai/nps/frontend/src/components/Layout.tsx`
- Create: `/Users/yr/ai/nps/frontend/src/components/PeriodSelector.tsx`
- Create: `/Users/yr/ai/nps/frontend/src/components/SurveyGraph.tsx`
- Create: `/Users/yr/ai/nps/frontend/src/components/NodeAnalysisPanel.tsx`
- Create: `/Users/yr/ai/nps/frontend/src/components/EvidenceMatrix.tsx`
- Create: `/Users/yr/ai/nps/frontend/src/components/IssueCardList.tsx`
- Create: `/Users/yr/ai/nps/frontend/src/components/LlmRunPanel.tsx`
- Create: `/Users/yr/ai/nps/frontend/src/styles.css`

- [ ] **Step 1: Create `package.json`**

```json
{
  "name": "nps-platform-workbench",
  "version": "0.1.0",
  "private": true,
  "type": "module",
  "scripts": {
    "dev": "vite --host 127.0.0.1",
    "build": "tsc && vite build",
    "preview": "vite preview --host 127.0.0.1"
  },
  "dependencies": {
    "@tanstack/react-query": "^5.59.0",
    "@vitejs/plugin-react": "^4.3.0",
    "react": "^18.3.1",
    "react-dom": "^18.3.1",
    "reactflow": "^11.11.4",
    "recharts": "^2.12.7",
    "vite": "^5.4.0"
  },
  "devDependencies": {
    "typescript": "^5.6.2"
  }
}
```

- [ ] **Step 2: Create HTML and entry**

```html
<!-- /Users/yr/ai/nps/frontend/index.html -->
<!doctype html>
<html lang="zh-CN">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>AI Native NPS Workbench</title>
  </head>
  <body>
    <div id="root"></div>
    <script type="module" src="/src/main.tsx"></script>
  </body>
</html>
```

```tsx
// /Users/yr/ai/nps/frontend/src/main.tsx
import React from "react";
import ReactDOM from "react-dom/client";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import App from "./App";
import "./styles.css";

const queryClient = new QueryClient();

ReactDOM.createRoot(document.getElementById("root") as HTMLElement).render(
  <React.StrictMode>
    <QueryClientProvider client={queryClient}>
      <App />
    </QueryClientProvider>
  </React.StrictMode>
);
```

- [ ] **Step 3: Create API client**

```tsx
// /Users/yr/ai/nps/frontend/src/api.ts
const API_BASE = "http://127.0.0.1:8000";

export async function fetchSurveyPath() {
  const response = await fetch(`${API_BASE}/survey/demo/path`);
  if (!response.ok) throw new Error("Failed to fetch survey path");
  return response.json();
}

export async function fetchEnduranceAnalysis() {
  const response = await fetch(`${API_BASE}/analysis/demo/endurance`);
  if (!response.ok) throw new Error("Failed to fetch endurance analysis");
  return response.json();
}

export async function fetchHarnessInfo() {
  const response = await fetch(`${API_BASE}/ai/demo/harness`);
  if (!response.ok) throw new Error("Failed to fetch harness info");
  return response.json();
}
```

- [ ] **Step 4: Create layout and period selector**

```tsx
// /Users/yr/ai/nps/frontend/src/components/Layout.tsx
import { ReactNode } from "react";

export function Layout({ children }: { children: ReactNode }) {
  return (
    <div className="appShell">
      <aside className="sidebar">
        <div className="brand">NPS Workbench</div>
        <nav>
          <a>月份</a>
          <a>问卷路径</a>
          <a>问题节点</a>
          <a>证据矩阵</a>
          <a>问题卡片</a>
          <a>LLM Harness</a>
        </nav>
      </aside>
      <main className="main">{children}</main>
    </div>
  );
}
```

```tsx
// /Users/yr/ai/nps/frontend/src/components/PeriodSelector.tsx
export function PeriodSelector() {
  return (
    <section className="toolbar">
      <label>
        月份
        <select defaultValue="2026-04">
          <option value="2026-04">2026-04</option>
          <option value="90d">90天滚动窗口</option>
        </select>
      </label>
      <span className="statusPill">续航补能垂直切片</span>
    </section>
  );
}
```

- [ ] **Step 5: Create survey graph component**

```tsx
// /Users/yr/ai/nps/frontend/src/components/SurveyGraph.tsx
import ReactFlow, { Background, Controls, Edge, Node } from "reactflow";
import "reactflow/dist/style.css";

export function SurveyGraph({ data }: { data: any }) {
  const nodes: Node[] = (data?.nodes ?? []).map((node: any, index: number) => ({
    id: node.id,
    data: { label: node.label },
    position: { x: (index % 2) * 280, y: index * 90 },
  }));
  const edges: Edge[] = (data?.edges ?? []).map((edge: any) => ({
    id: `${edge.source}-${edge.target}`,
    source: edge.source,
    target: edge.target,
    label: edge.label,
    animated: true,
  }));
  return (
    <section className="panel graphPanel">
      <h2>问卷路径</h2>
      <ReactFlow nodes={nodes} edges={edges} fitView>
        <Background />
        <Controls />
      </ReactFlow>
    </section>
  );
}
```

- [ ] **Step 6: Create analysis, evidence, issue card, and harness components**

```tsx
// /Users/yr/ai/nps/frontend/src/components/NodeAnalysisPanel.tsx
export function NodeAnalysisPanel({ analysis }: { analysis: any }) {
  const metrics = analysis?.metrics ?? {};
  return (
    <section className="panel">
      <h2>续航补能节点分析</h2>
      <div className="metricGrid">
        <div><strong>{metrics.n ?? "-"}</strong><span>样本数</span></div>
        <div><strong>{metrics.mean?.toFixed?.(2) ?? "-"}</strong><span>均值</span></div>
        <div><strong>{metrics.low_rate_0_8 ?? "-"}</strong><span>0-8低分率</span></div>
        <div><strong>{metrics.nps_like ?? "-"}</strong><span>NPS-like</span></div>
      </div>
    </section>
  );
}
```

```tsx
// /Users/yr/ai/nps/frontend/src/components/EvidenceMatrix.tsx
export function EvidenceMatrix({ evidence }: { evidence: any[] }) {
  return (
    <section className="panel">
      <h2>证据矩阵</h2>
      <table>
        <thead>
          <tr><th>证据类型</th><th>支持状态</th><th>说明</th></tr>
        </thead>
        <tbody>
          {(evidence ?? []).map((item, index) => (
            <tr key={index}>
              <td>{item.evidence_type}</td>
              <td>{item.support_status}</td>
              <td>{item.summary}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
```

```tsx
// /Users/yr/ai/nps/frontend/src/components/IssueCardList.tsx
export function IssueCardList({ card }: { card: any }) {
  if (!card) return null;
  return (
    <section className="panel">
      <h2>问题卡片</h2>
      <h3>{card.title}</h3>
      <p>{card["问题定义"]}</p>
      <dl>
        <dt>影响人群</dt><dd>{card["影响人群"]}</dd>
        <dt>可能机制</dt><dd>{card["可能机制"]}</dd>
        <dt>风险/置信度</dt><dd>{card["风险/置信度"]}</dd>
      </dl>
      <h4>建议动作</h4>
      <ul>{(card["建议动作"] ?? []).map((item: string) => <li key={item}>{item}</li>)}</ul>
    </section>
  );
}
```

```tsx
// /Users/yr/ai/nps/frontend/src/components/LlmRunPanel.tsx
export function LlmRunPanel({ info }: { info: any }) {
  return (
    <section className="panel">
      <h2>LLM Harness</h2>
      <p>{info?.llm_unit}</p>
      <div className="tagList">
        {(info?.transparent_fields ?? []).map((field: string) => <span key={field}>{field}</span>)}
      </div>
    </section>
  );
}
```

- [ ] **Step 7: Compose the app**

```tsx
// /Users/yr/ai/nps/frontend/src/App.tsx
import { useQuery } from "@tanstack/react-query";
import { fetchEnduranceAnalysis, fetchHarnessInfo, fetchSurveyPath } from "./api";
import { EvidenceMatrix } from "./components/EvidenceMatrix";
import { IssueCardList } from "./components/IssueCardList";
import { Layout } from "./components/Layout";
import { LlmRunPanel } from "./components/LlmRunPanel";
import { NodeAnalysisPanel } from "./components/NodeAnalysisPanel";
import { PeriodSelector } from "./components/PeriodSelector";
import { SurveyGraph } from "./components/SurveyGraph";

export default function App() {
  const survey = useQuery({ queryKey: ["survey-path"], queryFn: fetchSurveyPath });
  const analysis = useQuery({ queryKey: ["endurance-analysis"], queryFn: fetchEnduranceAnalysis });
  const harness = useQuery({ queryKey: ["harness"], queryFn: fetchHarnessInfo });

  return (
    <Layout>
      <PeriodSelector />
      <div className="grid">
        <SurveyGraph data={survey.data} />
        <NodeAnalysisPanel analysis={analysis.data} />
        <EvidenceMatrix evidence={analysis.data?.evidence_matrix ?? []} />
        <IssueCardList card={analysis.data?.issue_card} />
        <LlmRunPanel info={harness.data} />
      </div>
    </Layout>
  );
}
```

- [ ] **Step 8: Add styles**

```css
/* /Users/yr/ai/nps/frontend/src/styles.css */
body {
  margin: 0;
  font-family: Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
  color: #1f2933;
  background: #f6f7f9;
}

.appShell {
  display: grid;
  grid-template-columns: 220px 1fr;
  min-height: 100vh;
}

.sidebar {
  background: #17202a;
  color: white;
  padding: 20px;
}

.brand {
  font-size: 18px;
  font-weight: 700;
  margin-bottom: 24px;
}

.sidebar nav {
  display: grid;
  gap: 10px;
}

.sidebar a {
  color: #dbe4ee;
  font-size: 14px;
}

.main {
  padding: 20px;
}

.toolbar {
  display: flex;
  gap: 16px;
  align-items: center;
  margin-bottom: 16px;
}

.toolbar select {
  margin-left: 8px;
  padding: 6px 10px;
}

.statusPill,
.tagList span {
  display: inline-flex;
  align-items: center;
  border: 1px solid #b7c4d1;
  border-radius: 999px;
  padding: 4px 10px;
  background: white;
  font-size: 12px;
}

.grid {
  display: grid;
  grid-template-columns: 1.2fr 1fr;
  gap: 16px;
}

.panel {
  background: white;
  border: 1px solid #d9e0e7;
  border-radius: 8px;
  padding: 16px;
}

.graphPanel {
  height: 520px;
}

.metricGrid {
  display: grid;
  grid-template-columns: repeat(2, minmax(120px, 1fr));
  gap: 12px;
}

.metricGrid div {
  border: 1px solid #e1e7ed;
  border-radius: 6px;
  padding: 12px;
}

.metricGrid strong {
  display: block;
  font-size: 24px;
}

.metricGrid span {
  color: #637083;
  font-size: 13px;
}

table {
  width: 100%;
  border-collapse: collapse;
}

th,
td {
  border-bottom: 1px solid #e5ebf0;
  padding: 8px;
  text-align: left;
  vertical-align: top;
}

.tagList {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
```

- [ ] **Step 9: Install frontend dependencies and build**

Run:

```bash
cd /Users/yr/ai/nps/frontend
npm install
npm run build
```

Expected: Vite build completes successfully.

- [ ] **Step 10: Run backend and frontend together**

Terminal 1:

```bash
cd /Users/yr/ai/nps
source "$HOME/.base-env/bin/activate"
nps serve --host 127.0.0.1 --port 8000
```

Terminal 2:

```bash
cd /Users/yr/ai/nps/frontend
npm run dev -- --port 5173
```

Expected: `http://127.0.0.1:5173` displays the workbench with the questionnaire path, endurance analysis, evidence matrix, issue card, and LLM Harness panel.

- [ ] **Step 11: Verification checkpoint**

Run:

```bash
cd /Users/yr/ai/nps/frontend
npm run build
```

Expected: build succeeds.

---

### Task 11: dbt Offline Project

**Files:**
- Create: `/Users/yr/ai/nps/dbt_nps/dbt_project.yml`
- Create: `/Users/yr/ai/nps/dbt_nps/profiles.example.yml`
- Create: `/Users/yr/ai/nps/dbt_nps/models/sources.yml`
- Create: `/Users/yr/ai/nps/dbt_nps/models/staging/stg_raw_excel_row.sql`
- Create: `/Users/yr/ai/nps/dbt_nps/models/staging/stg_core_question_node.sql`
- Create: `/Users/yr/ai/nps/dbt_nps/models/intermediate/int_answer_long.sql`
- Create: `/Users/yr/ai/nps/dbt_nps/models/intermediate/int_survey_path.sql`
- Create: `/Users/yr/ai/nps/dbt_nps/models/marts/mart_monthly_nps_overview.sql`
- Create: `/Users/yr/ai/nps/dbt_nps/models/marts/mart_issue_card_tracking.sql`
- Create: `/Users/yr/ai/nps/dbt_nps/models/marts/mart_model_evidence_matrix.sql`

- [ ] **Step 1: Create dbt project config**

```yaml
# /Users/yr/ai/nps/dbt_nps/dbt_project.yml
name: "dbt_nps"
version: "0.1.0"
config-version: 2

profile: "dbt_nps"

model-paths: ["models"]

models:
  dbt_nps:
    staging:
      +materialized: view
    intermediate:
      +materialized: view
    marts:
      +materialized: table
```

```yaml
# /Users/yr/ai/nps/dbt_nps/profiles.example.yml
dbt_nps:
  target: dev
  outputs:
    dev:
      type: postgres
      host: localhost
      user: postgres
      password: postgres
      port: 5432
      dbname: nps
      schema: dbt_nps
      threads: 4
```

- [ ] **Step 2: Create sources**

```yaml
# /Users/yr/ai/nps/dbt_nps/models/sources.yml
version: 2

sources:
  - name: raw
    schema: raw
    tables:
      - name: excel_row
      - name: import_sheet
      - name: import_file
  - name: core
    schema: core
    tables:
      - name: question_node
      - name: question_edge
      - name: response
      - name: answer_score
      - name: answer_choice
      - name: answer_text
  - name: semantic
    schema: semantic
    tables:
      - name: analysis_node
      - name: analysis_edge
  - name: analytics
    schema: analytics
    tables:
      - name: evidence_item
      - name: issue_card
      - name: issue_card_evidence
```

- [ ] **Step 3: Create staging models**

```sql
-- /Users/yr/ai/nps/dbt_nps/models/staging/stg_raw_excel_row.sql
select
  id as raw_row_id,
  import_sheet_id,
  row_index,
  row_json
from {{ source('raw', 'excel_row') }}
```

```sql
-- /Users/yr/ai/nps/dbt_nps/models/staging/stg_core_question_node.sql
select
  id as question_node_id,
  survey_version_id,
  source_column,
  display_name,
  module,
  question_type,
  is_score,
  is_open_text,
  ordinal,
  confidence
from {{ source('core', 'question_node') }}
```

- [ ] **Step 4: Create intermediate models**

```sql
-- /Users/yr/ai/nps/dbt_nps/models/intermediate/int_answer_long.sql
select
  s.response_id,
  s.question_node_id,
  q.display_name as question_name,
  q.module,
  'score' as answer_kind,
  s.score_value::text as answer_value
from {{ source('core', 'answer_score') }} s
join {{ source('core', 'question_node') }} q on q.id = s.question_node_id

union all

select
  c.response_id,
  c.question_node_id,
  q.display_name as question_name,
  q.module,
  'choice' as answer_kind,
  c.option_value as answer_value
from {{ source('core', 'answer_choice') }} c
join {{ source('core', 'question_node') }} q on q.id = c.question_node_id

union all

select
  t.response_id,
  t.question_node_id,
  q.display_name as question_name,
  q.module,
  'text' as answer_kind,
  t.text_value as answer_value
from {{ source('core', 'answer_text') }} t
join {{ source('core', 'question_node') }} q on q.id = t.question_node_id
```

```sql
-- /Users/yr/ai/nps/dbt_nps/models/intermediate/int_survey_path.sql
select
  e.id as edge_id,
  source_q.display_name as source_question,
  target_q.display_name as target_question,
  e.edge_type,
  e.condition_json,
  e.confidence
from {{ source('core', 'question_edge') }} e
join {{ source('core', 'question_node') }} source_q on source_q.id = e.source_question_id
join {{ source('core', 'question_node') }} target_q on target_q.id = e.target_question_id
```

- [ ] **Step 5: Create marts**

```sql
-- /Users/yr/ai/nps/dbt_nps/models/marts/mart_monthly_nps_overview.sql
select
  q.module,
  q.display_name as question_name,
  count(*) as n,
  avg(s.score_value) as mean_score,
  avg(case when s.score_value >= 9 then 1 else 0 end) as promoter_rate,
  avg(case when s.score_value <= 6 then 1 else 0 end) as detractor_rate,
  avg(case when s.score_value >= 9 then 1 else 0 end)
    - avg(case when s.score_value <= 6 then 1 else 0 end) as nps_like
from {{ source('core', 'answer_score') }} s
join {{ source('core', 'question_node') }} q on q.id = s.question_node_id
group by 1, 2
```

```sql
-- /Users/yr/ai/nps/dbt_nps/models/marts/mart_issue_card_tracking.sql
select
  c.id as issue_card_id,
  c.title,
  c.card_json,
  count(e.evidence_item_id) as evidence_count
from {{ source('analytics', 'issue_card') }} c
left join {{ source('analytics', 'issue_card_evidence') }} e on e.issue_card_id = c.id
group by 1, 2, 3
```

```sql
-- /Users/yr/ai/nps/dbt_nps/models/marts/mart_model_evidence_matrix.sql
select
  evidence_type,
  support_status,
  count(*) as evidence_count
from {{ source('analytics', 'evidence_item') }}
group by 1, 2
```

- [ ] **Step 6: Install dbt and verify parse**

Run:

```bash
source "$HOME/.base-env/bin/activate"
uv pip install dbt-core dbt-postgres
cd /Users/yr/ai/nps/dbt_nps
dbt parse --profiles-dir .
```

Expected: dbt parses the project. If `profiles.yml` is missing, copy `profiles.example.yml` to `profiles.yml` for local verification.

- [ ] **Step 7: Verification checkpoint**

Run:

```bash
cd /Users/yr/ai/nps/dbt_nps
dbt parse --profiles-dir .
```

Expected: parse succeeds.

---

### Task 12: Integration Verification And Documentation Update

**Files:**
- Modify: `/Users/yr/ai/nps/README.md`
- Create: `/Users/yr/ai/nps/docs/phase1_vertical_slice_acceptance.md`

- [ ] **Step 1: Run all backend tests**

Run:

```bash
cd /Users/yr/ai/nps
source "$HOME/.base-env/bin/activate"
pytest -q
```

Expected: all tests pass.

- [ ] **Step 2: Build frontend**

Run:

```bash
cd /Users/yr/ai/nps/frontend
npm run build
```

Expected: build succeeds.

- [ ] **Step 3: Parse dbt project**

Run:

```bash
cd /Users/yr/ai/nps/dbt_nps
dbt parse --profiles-dir .
```

Expected: parse succeeds.

- [ ] **Step 4: Update README with runbook**

Add this section to `/Users/yr/ai/nps/README.md`:

```markdown
## Phase 1 vertical slice

### Backend

```bash
cd /Users/yr/ai/nps
source "$HOME/.base-env/bin/activate"
export DATABASE_URL="postgresql+psycopg://postgres:postgres@localhost:5432/nps"
alembic upgrade head
nps serve --host 127.0.0.1 --port 8000
```

### Frontend

```bash
cd /Users/yr/ai/nps/frontend
npm install
npm run dev -- --port 5173
```

Open `http://127.0.0.1:5173`.

### Offline dbt

```bash
cd /Users/yr/ai/nps/dbt_nps
dbt parse --profiles-dir .
```
```

- [ ] **Step 5: Create acceptance note**

```markdown
# Phase 1 Vertical Slice Acceptance

## Acceptance path

The MVP acceptance path is:

`2026-04 -> 产品体验模块 -> 产品体验改进方向 -> 续航补能评分 -> 续航补能不满意原因 -> LLM语义拆解 -> 证据矩阵 -> 问题卡片`

## Verified commands

- `pytest -q`
- `npm run build` under `frontend/`
- `dbt parse --profiles-dir .` under `dbt_nps/`

## Expected UI

The workbench displays:

- 月份选择。
- 续航补能问卷路径。
- 续航补能节点评分指标。
- 统计、LLM、驱动证据矩阵。
- 标准化问题卡片。
- LLM Harness 透明字段。

## Boundary

This phase proves the architecture and vertical slice. Broader monthly imports, complete model persistence, real DeepSeek execution, advanced causal models, and production permissions are implemented in follow-up plans.
```

- [ ] **Step 6: Final verification checkpoint**

Run:

```bash
cd /Users/yr/ai/nps
pytest -q
cd /Users/yr/ai/nps/frontend
npm run build
cd /Users/yr/ai/nps/dbt_nps
dbt parse --profiles-dir .
```

Expected: all commands succeed.

## Follow-Up Plans After Phase 1

Create separate plan documents after this vertical slice is accepted:

1. **PG Persistence Completion Plan**: persist imported workbook profiles, normalized answers, semantic nodes, analysis edges, evidence, and issue cards into PostgreSQL instead of demo in-memory endpoints.
2. **DeepSeek Provider Plan**: add a production DeepSeek-compatible provider with concurrency control, retries, prompt versioning, raw output persistence, and human overrides.
3. **Full Monthly Import Plan**: import both current sheets into PG, infer all modules, compare question versions, and run monthly analysis by module.
4. **Advanced Model Suite Plan**: add bootstrap intervals, regularized regression, tree models, SHAP, VIF diagnostics, and causal model wrappers.
5. **Workbench Expansion Plan**: connect UI to persisted PG-backed endpoints, add cross-month views, KPI views, and graph traversal from top-down, bottom-up, and horizontal association directions.

## Self-Review Checklist

- Spec coverage: This plan covers the first executable vertical slice for Excel import, structure inference, semantic graph, LLM Harness, model tools, UI, and dbt offline project.
- dbt boundary: dbt is explicitly offline and not an online Pipeline dependency.
- Pipeline meaning: Pipeline is defined as NPS analysis expansion, not ETL.
- Analysis suite placement: tools are embedded in the analysis path, not a separate summary page.
- Placeholder scan: the plan uses concrete paths, commands, and initial code. It avoids unresolved placeholder markers and undefined acceptance language.
- Remaining scope: advanced persistence and production DeepSeek execution are intentionally split into follow-up plans after this vertical slice proves the architecture.
