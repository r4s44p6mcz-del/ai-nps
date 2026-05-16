# Generic NPS Workbench Phase 2 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the first real system workbench: generic `scope -> module -> question -> answer_bundle -> analysis -> evidence -> issue` flow, no longer hard-coded to 续航补能.

**Architecture:** Backend exposes object-driven APIs over the existing PostgreSQL schema. Python services construct scopes, survey trees, module/question inventories, answer bundles, analysis availability, and generic evidence from initialized DB data. Frontend becomes a system workbench with scope selector, module/question browser, answer bundle detail, evidence panel, and a Harness drawer attached to analysis nodes.

**Tech Stack:** FastAPI, SQLAlchemy, PostgreSQL, Pydantic, React, TypeScript, TanStack Query, React Flow, Vite, pytest, browser validation.

**Repository Note:** `/Users/yr/ai/nps` is currently not a git repository. Each task ends with a verification checkpoint. If the project is later initialized as git, convert each checkpoint into a normal commit.

---

## File Structure

Backend files:

- Create `src/nps_platform/schemas/workbench.py`
  - Pydantic response models for scopes, modules, questions, bundles, analysis tools, evidence, and Harness traces.
- Create `src/nps_platform/services/workbench.py`
  - SQLAlchemy-backed read service for generic workbench objects.
- Create `src/nps_platform/services/bundles.py`
  - Builds answer bundles from score/choice/text/node-state facts.
- Create `src/nps_platform/services/analysis_tools.py`
  - Declares which analysis tools are available for a selected object.
- Create `src/nps_platform/api/routes_workbench.py`
  - FastAPI routes under `/api`.
- Modify `src/nps_platform/api/app.py`
  - Register workbench routes.
- Keep `src/nps_platform/api/routes_survey.py`, `routes_analysis.py`, and demo endpoints during transition, but the frontend must stop using them.

Tests:

- Create `tests/test_workbench_services.py`
- Create `tests/test_workbench_api.py`

Frontend files:

- Modify `frontend/src/api.ts`
  - Replace demo fetchers with workbench fetchers.
- Create `frontend/src/types/workbench.ts`
  - Shared TypeScript interfaces.
- Create `frontend/src/components/ScopeBar.tsx`
- Create `frontend/src/components/ModuleQuestionBrowser.tsx`
- Create `frontend/src/components/AnswerBundlePanel.tsx`
- Create `frontend/src/components/AnalysisToolRail.tsx`
- Create `frontend/src/components/HarnessDrawer.tsx`
- Create `frontend/src/components/WorkbenchShell.tsx`
- Modify `frontend/src/App.tsx`
  - Use new object-driven workbench.
- Modify `frontend/src/styles.css`
  - System workbench layout and responsive states.

Validation:

- Backend: `PYTHONPATH=src $HOME/.base-env/bin/pytest -q`
- Frontend: `npm run build`
- Browser: open `http://127.0.0.1:5174/`, verify all current 4 月 modules/questions are navigable, no console errors, no horizontal overflow.

---

### Task 1: Add Workbench Schemas

**Files:**
- Create: `src/nps_platform/schemas/workbench.py`
- Test: `tests/test_workbench_services.py`

- [ ] **Step 1: Write failing schema serialization test**

Add to `tests/test_workbench_services.py`:

```python
from nps_platform.schemas.workbench import (
    AnalysisTool,
    AnswerBundleResponse,
    ModuleSummary,
    QuestionSummary,
    ScopeSummary,
)


def test_workbench_schema_serializes_core_objects():
    scope = ScopeSummary(
        scope_id="2026-04:4月总体:all",
        period_key="2026-04",
        sheet_name="4月总体",
        survey_version_id="survey-1",
        response_count=324,
        module_count=6,
        question_count=71,
        data_quality_warnings=[],
    )
    module = ModuleSummary(module_key="产品体验", display_name="产品体验", question_count=12)
    question = QuestionSummary(
        question_id="q1",
        display_name="产品体验评分",
        source_column="产品体验",
        module="产品体验",
        question_type="score",
        has_score=True,
        has_choice=False,
        has_text=False,
        reached_count=324,
        answered_count=324,
    )
    tool = AnalysisTool(
        tool_key="metric",
        display_name="Metric",
        available=True,
        reason="score answers available",
    )
    bundle = AnswerBundleResponse(
        scope=scope,
        question=question,
        upstream_path=[],
        downstream_questions=[],
        score_summary={"n": 324, "mean": 8.0},
        choice_summary=[],
        text_summary={"count": 0, "samples": []},
        node_state={"reached": 324, "answered": 324, "not_answered": 0},
        available_tools=[tool],
    )

    assert scope.model_dump()["response_count"] == 324
    assert module.module_key == "产品体验"
    assert bundle.available_tools[0].tool_key == "metric"
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
PYTHONPATH=src $HOME/.base-env/bin/pytest tests/test_workbench_services.py::test_workbench_schema_serializes_core_objects -q
```

Expected: fail with `ModuleNotFoundError: No module named 'nps_platform.schemas.workbench'`.

- [ ] **Step 3: Create schema module**

Create `src/nps_platform/schemas/workbench.py`:

```python
from __future__ import annotations

from typing import Any

from pydantic import BaseModel


class ScopeSummary(BaseModel):
    scope_id: str
    period_key: str
    sheet_name: str
    survey_version_id: str
    response_count: int
    module_count: int
    question_count: int
    data_quality_warnings: list[str]


class ModuleSummary(BaseModel):
    module_key: str
    display_name: str
    question_count: int


class QuestionSummary(BaseModel):
    question_id: str
    display_name: str
    source_column: str
    module: str
    question_type: str
    has_score: bool
    has_choice: bool
    has_text: bool
    reached_count: int
    answered_count: int


class SurveyEdgeSummary(BaseModel):
    source_question_id: str
    target_question_id: str
    label: str
    condition: dict[str, Any]


class SurveyTreeResponse(BaseModel):
    scope: ScopeSummary
    nodes: list[QuestionSummary]
    edges: list[SurveyEdgeSummary]


class AnalysisTool(BaseModel):
    tool_key: str
    display_name: str
    available: bool
    reason: str


class ChoiceSummary(BaseModel):
    value: str
    count: int
    rate: float | None = None


class TextSummary(BaseModel):
    count: int
    samples: list[str]


class AnswerBundleResponse(BaseModel):
    scope: ScopeSummary
    question: QuestionSummary
    upstream_path: list[SurveyEdgeSummary]
    downstream_questions: list[QuestionSummary]
    score_summary: dict[str, Any]
    choice_summary: list[ChoiceSummary]
    text_summary: TextSummary
    node_state: dict[str, int]
    available_tools: list[AnalysisTool]


class HarnessTraceResponse(BaseModel):
    run_id: str | None = None
    task_id: str | None = None
    tool_key: str
    model_provider: str | None = None
    model_name: str | None = None
    prompt_template: str | None = None
    input_scope: dict[str, Any]
    transparent_fields: list[str]
    can_rerun: bool


class EvidenceSetResponse(BaseModel):
    scope: ScopeSummary
    subject_key: str
    evidence: list[dict[str, Any]]
    issue_candidates: list[dict[str, Any]]
```

- [ ] **Step 4: Run test to verify it passes**

Run:

```bash
PYTHONPATH=src $HOME/.base-env/bin/pytest tests/test_workbench_services.py::test_workbench_schema_serializes_core_objects -q
```

Expected: `1 passed`.

- [ ] **Step 5: Checkpoint**

Run:

```bash
PYTHONPATH=src $HOME/.base-env/bin/pytest tests/test_workbench_services.py -q
```

Expected: all tests in the file pass.

---

### Task 2: Implement Scope and Module Read Service

**Files:**
- Create: `src/nps_platform/services/workbench.py`
- Modify: `tests/test_workbench_services.py`

- [ ] **Step 1: Write failing service test against initialized PG**

Add to `tests/test_workbench_services.py`:

```python
from nps_platform.config import Settings
from nps_platform.services.workbench import WorkbenchService


def test_workbench_service_lists_initialized_scope_and_modules():
    service = WorkbenchService(Settings().database_url)

    scopes = service.list_scopes()
    scope = next(item for item in scopes if item.period_key == "2026-04")
    modules = service.list_modules(scope.scope_id)

    assert scope.sheet_name == "4月总体"
    assert scope.response_count == 324
    assert scope.question_count == 71
    assert any(module.module_key == "产品体验" for module in modules)
    assert sum(module.question_count for module in modules) == 71
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
PYTHONPATH=src $HOME/.base-env/bin/pytest tests/test_workbench_services.py::test_workbench_service_lists_initialized_scope_and_modules -q
```

Expected: fail with `ModuleNotFoundError: No module named 'nps_platform.services'`.

- [ ] **Step 3: Create service package and scope service**

Create `src/nps_platform/services/__init__.py`:

```python
"""Application services for object-driven NPS workbench APIs."""
```

Create `src/nps_platform/services/workbench.py`:

```python
from __future__ import annotations

from collections import Counter

from sqlalchemy import func, select

from nps_platform.db import make_session_factory
from nps_platform.models.core import QuestionNode, Response, SurveyVersion
from nps_platform.models.raw import ImportSheet
from nps_platform.schemas.workbench import ModuleSummary, ScopeSummary


class WorkbenchService:
    def __init__(self, database_url: str):
        self.session_factory = make_session_factory(database_url)

    def list_scopes(self) -> list[ScopeSummary]:
        with self.session_factory() as session:
            rows = session.execute(
                select(SurveyVersion, ImportSheet)
                .join(ImportSheet, SurveyVersion.import_sheet_id == ImportSheet.id)
                .order_by(SurveyVersion.period_key, ImportSheet.sheet_name)
            ).all()
            scopes: list[ScopeSummary] = []
            for survey_version, import_sheet in rows:
                response_count = session.scalar(
                    select(func.count(Response.id)).where(
                        Response.survey_version_id == survey_version.id
                    )
                ) or 0
                question_count = session.scalar(
                    select(func.count(QuestionNode.id)).where(
                        QuestionNode.survey_version_id == survey_version.id
                    )
                ) or 0
                module_count = session.scalar(
                    select(func.count(func.distinct(QuestionNode.module))).where(
                        QuestionNode.survey_version_id == survey_version.id
                    )
                ) or 0
                scopes.append(
                    ScopeSummary(
                        scope_id=self._scope_id(survey_version.period_key, import_sheet.sheet_name),
                        period_key=survey_version.period_key,
                        sheet_name=import_sheet.sheet_name,
                        survey_version_id=survey_version.id,
                        response_count=response_count,
                        module_count=module_count,
                        question_count=question_count,
                        data_quality_warnings=[],
                    )
                )
            return scopes

    def get_scope(self, scope_id: str) -> ScopeSummary:
        for scope in self.list_scopes():
            if scope.scope_id == scope_id:
                return scope
        raise ValueError(f"Unknown scope_id: {scope_id}")

    def list_modules(self, scope_id: str) -> list[ModuleSummary]:
        scope = self.get_scope(scope_id)
        with self.session_factory() as session:
            modules = session.scalars(
                select(QuestionNode.module).where(
                    QuestionNode.survey_version_id == scope.survey_version_id
                )
            ).all()
        counts = Counter(modules)
        return [
            ModuleSummary(module_key=module, display_name=module, question_count=count)
            for module, count in sorted(counts.items())
        ]

    @staticmethod
    def _scope_id(period_key: str, sheet_name: str) -> str:
        return f"{period_key}:{sheet_name}:all"
```

- [ ] **Step 4: Run test to verify it passes**

Run:

```bash
PYTHONPATH=src $HOME/.base-env/bin/pytest tests/test_workbench_services.py::test_workbench_service_lists_initialized_scope_and_modules -q
```

Expected: `1 passed`.

- [ ] **Step 5: Checkpoint**

Run:

```bash
PYTHONPATH=src $HOME/.base-env/bin/pytest tests/test_workbench_services.py -q
```

Expected: all current workbench service tests pass.

---

### Task 3: Add Survey Tree and Question Inventory

**Files:**
- Modify: `src/nps_platform/services/workbench.py`
- Modify: `tests/test_workbench_services.py`

- [ ] **Step 1: Write failing tests**

Add to `tests/test_workbench_services.py`:

```python
def test_workbench_service_lists_questions_by_module():
    service = WorkbenchService(Settings().database_url)
    scope = next(item for item in service.list_scopes() if item.period_key == "2026-04")

    questions = service.list_questions(scope.scope_id, module_key="产品体验")

    assert len(questions) > 1
    assert any(question.display_name == "产品体验评分" for question in questions)
    assert any(question.display_name == "续航补能评分" for question in questions)
    assert all(question.module == "产品体验" for question in questions)


def test_workbench_service_builds_survey_tree_with_branch_edges():
    service = WorkbenchService(Settings().database_url)
    scope = next(item for item in service.list_scopes() if item.period_key == "2026-04")

    tree = service.get_survey_tree(scope.scope_id)

    assert tree.scope.scope_id == scope.scope_id
    assert len(tree.nodes) == 71
    assert len(tree.edges) == 5
    assert [edge.label for edge in tree.edges] == [
        "0-8",
        "选择 产品体验",
        "0-8",
        "选择 续航补能",
        "0-8",
    ]
```

- [ ] **Step 2: Run tests to verify failure**

Run:

```bash
PYTHONPATH=src $HOME/.base-env/bin/pytest tests/test_workbench_services.py::test_workbench_service_lists_questions_by_module tests/test_workbench_services.py::test_workbench_service_builds_survey_tree_with_branch_edges -q
```

Expected: fail because methods are not implemented.

- [ ] **Step 3: Implement question inventory and survey tree**

Modify `src/nps_platform/services/workbench.py` imports:

```python
from nps_platform.api.db_readers import branch_condition_label
from nps_platform.models.core import AnswerChoice, AnswerScore, AnswerText, QuestionEdge
from nps_platform.schemas.workbench import (
    ModuleSummary,
    QuestionSummary,
    ScopeSummary,
    SurveyEdgeSummary,
    SurveyTreeResponse,
)
```

Add methods to `WorkbenchService`:

```python
    def list_questions(self, scope_id: str, module_key: str | None = None) -> list[QuestionSummary]:
        scope = self.get_scope(scope_id)
        with self.session_factory() as session:
            statement = (
                select(QuestionNode)
                .where(QuestionNode.survey_version_id == scope.survey_version_id)
                .order_by(QuestionNode.ordinal)
            )
            if module_key is not None:
                statement = statement.where(QuestionNode.module == module_key)
            nodes = session.scalars(statement).all()
            return [self._question_summary(session, node) for node in nodes]

    def get_survey_tree(self, scope_id: str) -> SurveyTreeResponse:
        scope = self.get_scope(scope_id)
        nodes = self.list_questions(scope_id)
        with self.session_factory() as session:
            edges = session.scalars(
                select(QuestionEdge).where(QuestionEdge.survey_version_id == scope.survey_version_id)
            ).all()
        return SurveyTreeResponse(
            scope=scope,
            nodes=nodes,
            edges=[
                SurveyEdgeSummary(
                    source_question_id=edge.source_question_id,
                    target_question_id=edge.target_question_id,
                    label=branch_condition_label(edge.condition_json),
                    condition=edge.condition_json,
                )
                for edge in edges
            ],
        )

    def _question_summary(self, session, node: QuestionNode) -> QuestionSummary:
        score_count = session.scalar(
            select(func.count(AnswerScore.id)).where(AnswerScore.question_node_id == node.id)
        ) or 0
        choice_count = session.scalar(
            select(func.count(AnswerChoice.id)).where(AnswerChoice.question_node_id == node.id)
        ) or 0
        text_count = session.scalar(
            select(func.count(AnswerText.id)).where(AnswerText.question_node_id == node.id)
        ) or 0
        answered_count = max(score_count, choice_count, text_count)
        reached_count = session.scalar(
            select(func.count(Response.id)).where(Response.survey_version_id == node.survey_version_id)
        ) or 0
        return QuestionSummary(
            question_id=node.id,
            display_name=node.display_name,
            source_column=node.source_column,
            module=node.module,
            question_type=node.question_type,
            has_score=score_count > 0,
            has_choice=choice_count > 0,
            has_text=text_count > 0,
            reached_count=reached_count,
            answered_count=answered_count,
        )
```

- [ ] **Step 4: Run tests**

Run:

```bash
PYTHONPATH=src $HOME/.base-env/bin/pytest tests/test_workbench_services.py::test_workbench_service_lists_questions_by_module tests/test_workbench_services.py::test_workbench_service_builds_survey_tree_with_branch_edges -q
```

Expected: both pass.

- [ ] **Step 5: Checkpoint**

Run:

```bash
PYTHONPATH=src $HOME/.base-env/bin/pytest tests/test_workbench_services.py -q
```

Expected: all current workbench service tests pass.

---

### Task 4: Build Generic Answer Bundle Service

**Files:**
- Create: `src/nps_platform/services/bundles.py`
- Modify: `src/nps_platform/services/workbench.py`
- Modify: `tests/test_workbench_services.py`

- [ ] **Step 1: Write failing answer bundle test**

Add to `tests/test_workbench_services.py`:

```python
def test_workbench_service_builds_answer_bundle_for_any_question_node():
    service = WorkbenchService(Settings().database_url)
    scope = next(item for item in service.list_scopes() if item.period_key == "2026-04")
    question = next(
        item for item in service.list_questions(scope.scope_id, module_key="产品体验")
        if item.display_name == "产品体验评分"
    )

    bundle = service.get_answer_bundle(scope.scope_id, question.question_id)

    assert bundle.question.question_id == question.question_id
    assert bundle.score_summary["n"] == 324
    assert bundle.score_summary["mean"] is not None
    assert bundle.node_state["answered"] == 324
    assert any(tool.tool_key == "metric" and tool.available for tool in bundle.available_tools)
```

- [ ] **Step 2: Run test to verify failure**

Run:

```bash
PYTHONPATH=src $HOME/.base-env/bin/pytest tests/test_workbench_services.py::test_workbench_service_builds_answer_bundle_for_any_question_node -q
```

Expected: fail because `get_answer_bundle` is missing.

- [ ] **Step 3: Create bundle builder**

Create `src/nps_platform/services/bundles.py`:

```python
from __future__ import annotations

from sqlalchemy import func, select

from nps_platform.analysis.metrics import score_metrics
from nps_platform.models.core import AnswerChoice, AnswerScore, AnswerText, QuestionNode, ResponseNodeState
from nps_platform.schemas.workbench import ChoiceSummary, TextSummary


def score_summary(session, question_id: str) -> dict:
    values = session.scalars(
        select(AnswerScore.score_value).where(AnswerScore.question_node_id == question_id)
    ).all()
    return score_metrics(values)


def choice_summary(session, question_id: str) -> list[ChoiceSummary]:
    rows = session.execute(
        select(AnswerChoice.option_value, func.count(AnswerChoice.id))
        .where(AnswerChoice.question_node_id == question_id)
        .group_by(AnswerChoice.option_value)
        .order_by(func.count(AnswerChoice.id).desc(), AnswerChoice.option_value)
    ).all()
    total = sum(count for _, count in rows)
    return [
        ChoiceSummary(value=value, count=count, rate=(count / total if total else None))
        for value, count in rows
    ]


def text_summary(session, question_id: str, sample_size: int = 5) -> TextSummary:
    count = session.scalar(
        select(func.count(AnswerText.id)).where(AnswerText.question_node_id == question_id)
    ) or 0
    samples = session.scalars(
        select(AnswerText.text_value)
        .where(AnswerText.question_node_id == question_id)
        .limit(sample_size)
    ).all()
    return TextSummary(count=count, samples=samples)


def node_state_summary(session, question_id: str) -> dict[str, int]:
    rows = session.execute(
        select(ResponseNodeState.state, func.count(ResponseNodeState.id))
        .where(ResponseNodeState.question_node_id == question_id)
        .group_by(ResponseNodeState.state)
    ).all()
    result = {state: count for state, count in rows}
    answered = result.get("answered", 0)
    not_answered = result.get("not_answered", 0)
    return {
        "reached": answered + not_answered,
        "answered": answered,
        "not_answered": not_answered,
    }


def get_question_node(session, question_id: str) -> QuestionNode:
    node = session.get(QuestionNode, question_id)
    if node is None:
        raise ValueError(f"Unknown question_id: {question_id}")
    return node
```

- [ ] **Step 4: Add analysis tool declaration**

Create `src/nps_platform/services/analysis_tools.py`:

```python
from __future__ import annotations

from nps_platform.schemas.workbench import AnalysisTool, ChoiceSummary, TextSummary


def available_tools(
    *,
    has_score: bool,
    choices: list[ChoiceSummary],
    texts: TextSummary,
) -> list[AnalysisTool]:
    return [
        AnalysisTool(
            tool_key="metric",
            display_name="Metric",
            available=has_score,
            reason="score answers available" if has_score else "no score answers",
        ),
        AnalysisTool(
            tool_key="path",
            display_name="Path",
            available=True,
            reason="node state is available",
        ),
        AnalysisTool(
            tool_key="segment",
            display_name="Segment",
            available=has_score or bool(choices),
            reason="score or choice facts available" if has_score or choices else "no analyzable facts",
        ),
        AnalysisTool(
            tool_key="driver",
            display_name="Driver",
            available=has_score,
            reason="score answers can be compared with overall recommendation" if has_score else "no score answers",
        ),
        AnalysisTool(
            tool_key="text_semantic",
            display_name="Text Semantic",
            available=texts.count > 0,
            reason="open text answers available" if texts.count > 0 else "no open text answers",
        ),
        AnalysisTool(
            tool_key="evidence_synthesis",
            display_name="Evidence Synthesis",
            available=has_score or bool(choices) or texts.count > 0,
            reason="at least one evidence source is available",
        ),
    ]
```

- [ ] **Step 5: Wire bundle method into WorkbenchService**

Modify `src/nps_platform/services/workbench.py` imports:

```python
from nps_platform.services.analysis_tools import available_tools
from nps_platform.services.bundles import (
    choice_summary,
    get_question_node,
    node_state_summary,
    score_summary,
    text_summary,
)
from nps_platform.schemas.workbench import AnswerBundleResponse
```

Add method:

```python
    def get_answer_bundle(self, scope_id: str, question_id: str) -> AnswerBundleResponse:
        scope = self.get_scope(scope_id)
        with self.session_factory() as session:
            node = get_question_node(session, question_id)
            question = self._question_summary(session, node)
            scores = score_summary(session, question_id)
            choices = choice_summary(session, question_id)
            texts = text_summary(session, question_id)
            states = node_state_summary(session, question_id)
            tools = available_tools(
                has_score=scores.get("n", 0) > 0,
                choices=choices,
                texts=texts,
            )
            return AnswerBundleResponse(
                scope=scope,
                question=question,
                upstream_path=[],
                downstream_questions=[],
                score_summary=scores,
                choice_summary=choices,
                text_summary=texts,
                node_state=states,
                available_tools=tools,
            )
```

- [ ] **Step 6: Run test**

Run:

```bash
PYTHONPATH=src $HOME/.base-env/bin/pytest tests/test_workbench_services.py::test_workbench_service_builds_answer_bundle_for_any_question_node -q
```

Expected: pass.

- [ ] **Step 7: Checkpoint**

Run:

```bash
PYTHONPATH=src $HOME/.base-env/bin/pytest tests/test_workbench_services.py -q
```

Expected: all service tests pass.

---

### Task 5: Add Generic Workbench API Routes

**Files:**
- Create: `src/nps_platform/api/routes_workbench.py`
- Modify: `src/nps_platform/api/app.py`
- Create: `tests/test_workbench_api.py`

- [ ] **Step 1: Write failing API tests**

Create `tests/test_workbench_api.py`:

```python
from fastapi.testclient import TestClient

from nps_platform.api.app import create_app


def test_workbench_scope_and_modules_api():
    client = TestClient(create_app())

    scopes_response = client.get("/api/scopes")
    assert scopes_response.status_code == 200
    scopes = scopes_response.json()
    scope = next(item for item in scopes if item["period_key"] == "2026-04")

    modules_response = client.get(f"/api/scopes/{scope['scope_id']}/modules")
    assert modules_response.status_code == 200
    modules = modules_response.json()
    assert any(module["module_key"] == "产品体验" for module in modules)


def test_workbench_question_bundle_api():
    client = TestClient(create_app())
    scope = next(item for item in client.get("/api/scopes").json() if item["period_key"] == "2026-04")
    questions = client.get(f"/api/scopes/{scope['scope_id']}/modules/产品体验/questions").json()
    question = next(item for item in questions if item["display_name"] == "产品体验评分")

    response = client.get(f"/api/scopes/{scope['scope_id']}/questions/{question['question_id']}/bundle")

    assert response.status_code == 200
    body = response.json()
    assert body["question"]["display_name"] == "产品体验评分"
    assert body["score_summary"]["n"] == 324
    assert any(tool["tool_key"] == "metric" for tool in body["available_tools"])
```

- [ ] **Step 2: Run tests to verify failure**

Run:

```bash
PYTHONPATH=src $HOME/.base-env/bin/pytest tests/test_workbench_api.py -q
```

Expected: fail with 404 for `/api/scopes`.

- [ ] **Step 3: Create routes**

Create `src/nps_platform/api/routes_workbench.py`:

```python
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from nps_platform.config import Settings
from nps_platform.schemas.workbench import (
    AnswerBundleResponse,
    ModuleSummary,
    QuestionSummary,
    ScopeSummary,
    SurveyTreeResponse,
)
from nps_platform.services.workbench import WorkbenchService

router = APIRouter(prefix="/api", tags=["workbench"])


def service() -> WorkbenchService:
    return WorkbenchService(Settings().database_url)


@router.get("/scopes", response_model=list[ScopeSummary])
def list_scopes() -> list[ScopeSummary]:
    return service().list_scopes()


@router.get("/scopes/{scope_id}/summary", response_model=ScopeSummary)
def get_scope_summary(scope_id: str) -> ScopeSummary:
    try:
        return service().get_scope(scope_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/scopes/{scope_id}/modules", response_model=list[ModuleSummary])
def list_modules(scope_id: str) -> list[ModuleSummary]:
    return service().list_modules(scope_id)


@router.get("/scopes/{scope_id}/modules/{module_key}/questions", response_model=list[QuestionSummary])
def list_questions(scope_id: str, module_key: str) -> list[QuestionSummary]:
    return service().list_questions(scope_id, module_key=module_key)


@router.get("/scopes/{scope_id}/survey-tree", response_model=SurveyTreeResponse)
def get_survey_tree(scope_id: str) -> SurveyTreeResponse:
    return service().get_survey_tree(scope_id)


@router.get("/scopes/{scope_id}/questions/{question_id}/bundle", response_model=AnswerBundleResponse)
def get_answer_bundle(scope_id: str, question_id: str) -> AnswerBundleResponse:
    try:
        return service().get_answer_bundle(scope_id, question_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
```

- [ ] **Step 4: Register router**

Modify `src/nps_platform/api/app.py`:

```python
from nps_platform.api.routes_workbench import router as workbench_router
```

Inside `create_app()` after existing routers:

```python
    app.include_router(workbench_router)
```

- [ ] **Step 5: Run tests**

Run:

```bash
PYTHONPATH=src $HOME/.base-env/bin/pytest tests/test_workbench_api.py -q
```

Expected: pass.

- [ ] **Step 6: Checkpoint**

Run:

```bash
PYTHONPATH=src $HOME/.base-env/bin/pytest tests/test_workbench_api.py tests/test_workbench_services.py -q
```

Expected: all workbench tests pass.

---

### Task 6: Add Frontend Types and API Client

**Files:**
- Create: `frontend/src/types/workbench.ts`
- Modify: `frontend/src/api.ts`

- [ ] **Step 1: Replace frontend API types with workbench types**

Create `frontend/src/types/workbench.ts`:

```typescript
export type ScopeSummary = {
  scope_id: string;
  period_key: string;
  sheet_name: string;
  survey_version_id: string;
  response_count: number;
  module_count: number;
  question_count: number;
  data_quality_warnings: string[];
};

export type ModuleSummary = {
  module_key: string;
  display_name: string;
  question_count: number;
};

export type QuestionSummary = {
  question_id: string;
  display_name: string;
  source_column: string;
  module: string;
  question_type: string;
  has_score: boolean;
  has_choice: boolean;
  has_text: boolean;
  reached_count: number;
  answered_count: number;
};

export type SurveyEdgeSummary = {
  source_question_id: string;
  target_question_id: string;
  label: string;
  condition: Record<string, unknown>;
};

export type SurveyTreeResponse = {
  scope: ScopeSummary;
  nodes: QuestionSummary[];
  edges: SurveyEdgeSummary[];
};

export type AnalysisTool = {
  tool_key: string;
  display_name: string;
  available: boolean;
  reason: string;
};

export type ChoiceSummary = {
  value: string;
  count: number;
  rate?: number | null;
};

export type TextSummary = {
  count: number;
  samples: string[];
};

export type AnswerBundleResponse = {
  scope: ScopeSummary;
  question: QuestionSummary;
  upstream_path: SurveyEdgeSummary[];
  downstream_questions: QuestionSummary[];
  score_summary: Record<string, unknown>;
  choice_summary: ChoiceSummary[];
  text_summary: TextSummary;
  node_state: Record<string, number>;
  available_tools: AnalysisTool[];
};
```

- [ ] **Step 2: Add generic fetchers**

Modify `frontend/src/api.ts` to keep `API_BASE` and `fetchJson`, then add:

```typescript
import type {
  AnswerBundleResponse,
  ModuleSummary,
  QuestionSummary,
  ScopeSummary,
  SurveyTreeResponse,
} from "./types/workbench";

export function fetchScopes() {
  return fetchJson<ScopeSummary[]>("/api/scopes", "Failed to fetch scopes");
}

export function fetchScopeSummary(scopeId: string) {
  return fetchJson<ScopeSummary>(
    `/api/scopes/${encodeURIComponent(scopeId)}/summary`,
    "Failed to fetch scope summary",
  );
}

export function fetchModules(scopeId: string) {
  return fetchJson<ModuleSummary[]>(
    `/api/scopes/${encodeURIComponent(scopeId)}/modules`,
    "Failed to fetch modules",
  );
}

export function fetchQuestions(scopeId: string, moduleKey: string) {
  return fetchJson<QuestionSummary[]>(
    `/api/scopes/${encodeURIComponent(scopeId)}/modules/${encodeURIComponent(moduleKey)}/questions`,
    "Failed to fetch questions",
  );
}

export function fetchSurveyTree(scopeId: string) {
  return fetchJson<SurveyTreeResponse>(
    `/api/scopes/${encodeURIComponent(scopeId)}/survey-tree`,
    "Failed to fetch survey tree",
  );
}

export function fetchAnswerBundle(scopeId: string, questionId: string) {
  return fetchJson<AnswerBundleResponse>(
    `/api/scopes/${encodeURIComponent(scopeId)}/questions/${encodeURIComponent(questionId)}/bundle`,
    "Failed to fetch answer bundle",
  );
}
```

Remove unused demo fetchers from `App.tsx` in Task 8, but keep old exports temporarily if TypeScript still references them.

- [ ] **Step 3: Verify frontend typecheck fails only if old imports remain**

Run:

```bash
npm run build
```

Expected: may fail if imports are unused or conflicting. Do not fix `App.tsx` until Task 8 unless the compiler requires it.

---

### Task 7: Build Workbench Components

**Files:**
- Create: `frontend/src/components/ScopeBar.tsx`
- Create: `frontend/src/components/ModuleQuestionBrowser.tsx`
- Create: `frontend/src/components/AnswerBundlePanel.tsx`
- Create: `frontend/src/components/AnalysisToolRail.tsx`
- Create: `frontend/src/components/HarnessDrawer.tsx`
- Create: `frontend/src/components/WorkbenchShell.tsx`

- [ ] **Step 1: Create ScopeBar**

Create `frontend/src/components/ScopeBar.tsx`:

```tsx
import type { ScopeSummary } from "../types/workbench";

export function ScopeBar({
  scopes,
  selectedScopeId,
  onSelectScope,
}: {
  scopes: ScopeSummary[];
  selectedScopeId?: string;
  onSelectScope: (scopeId: string) => void;
}) {
  const selected = scopes.find((scope) => scope.scope_id === selectedScopeId) ?? scopes[0];
  return (
    <section className="scopeBar" id="scope">
      <label htmlFor="scope-select">分析范围</label>
      <select
        id="scope-select"
        name="scope"
        value={selected?.scope_id ?? ""}
        onChange={(event) => onSelectScope(event.target.value)}
      >
        {scopes.map((scope) => (
          <option key={scope.scope_id} value={scope.scope_id}>
            {scope.period_key} / {scope.sheet_name}
          </option>
        ))}
      </select>
      {selected ? (
        <div className="scopeMeta">
          <span>{selected.response_count} 答卷</span>
          <span>{selected.module_count} 模块</span>
          <span>{selected.question_count} 问题</span>
        </div>
      ) : null}
    </section>
  );
}
```

- [ ] **Step 2: Create ModuleQuestionBrowser**

Create `frontend/src/components/ModuleQuestionBrowser.tsx`:

```tsx
import type { ModuleSummary, QuestionSummary } from "../types/workbench";

export function ModuleQuestionBrowser({
  modules,
  questions,
  selectedModule,
  selectedQuestionId,
  onSelectModule,
  onSelectQuestion,
}: {
  modules: ModuleSummary[];
  questions: QuestionSummary[];
  selectedModule?: string;
  selectedQuestionId?: string;
  onSelectModule: (moduleKey: string) => void;
  onSelectQuestion: (questionId: string) => void;
}) {
  return (
    <section className="panel browserPanel" id="question-browser">
      <div className="panelHeader">
        <h2>模块与问题</h2>
        <span>{questions.length} 问题</span>
      </div>
      <div className="moduleTabs">
        {modules.map((module) => (
          <button
            className={module.module_key === selectedModule ? "tab active" : "tab"}
            key={module.module_key}
            type="button"
            onClick={() => onSelectModule(module.module_key)}
          >
            {module.display_name}
            <span>{module.question_count}</span>
          </button>
        ))}
      </div>
      <div className="questionList">
        {questions.map((question) => (
          <button
            className={question.question_id === selectedQuestionId ? "question active" : "question"}
            key={question.question_id}
            type="button"
            onClick={() => onSelectQuestion(question.question_id)}
          >
            <strong>{question.display_name}</strong>
            <span>
              {question.question_type} · {question.answered_count}/{question.reached_count}
            </span>
          </button>
        ))}
      </div>
    </section>
  );
}
```

- [ ] **Step 3: Create AnswerBundlePanel**

Create `frontend/src/components/AnswerBundlePanel.tsx`:

```tsx
import type { AnswerBundleResponse } from "../types/workbench";

function formatNumber(value: unknown, digits = 2) {
  if (typeof value !== "number" || Number.isNaN(value)) return "-";
  return Number.isInteger(value) ? String(value) : value.toFixed(digits);
}

export function AnswerBundlePanel({ bundle }: { bundle?: AnswerBundleResponse }) {
  const metrics = bundle?.score_summary ?? {};
  return (
    <section className="panel bundlePanel" id="answer-bundle">
      <div className="panelHeader">
        <h2>{bundle?.question.display_name ?? "问题节点"}</h2>
        <span>{bundle?.question.module ?? "-"}</span>
      </div>
      <div className="objectStrip">
        <span>评分 {bundle?.question.has_score ? "可用" : "无"}</span>
        <span>选项 {bundle?.question.has_choice ? "可用" : "无"}</span>
        <span>文本 {bundle?.question.has_text ? "可用" : "无"}</span>
      </div>
      <div className="metricGrid">
        <div><strong>{formatNumber(metrics.n, 0)}</strong><span>样本数</span></div>
        <div><strong>{formatNumber(metrics.mean)}</strong><span>均值</span></div>
        <div><strong>{formatNumber(metrics.low_rate_0_8)}</strong><span>0-8低分率</span></div>
        <div><strong>{formatNumber(metrics.nps_like)}</strong><span>NPS-like</span></div>
      </div>
      <div className="twoColumns">
        <div>
          <h3>选项</h3>
          {(bundle?.choice_summary ?? []).slice(0, 8).map((choice) => (
            <div className="dataRow" key={choice.value}>
              <span>{choice.value}</span>
              <strong>{choice.count}</strong>
            </div>
          ))}
          {bundle?.choice_summary.length === 0 ? <p className="emptyText">无选项数据</p> : null}
        </div>
        <div>
          <h3>主观反馈</h3>
          <strong>{bundle?.text_summary.count ?? 0} 条</strong>
          {(bundle?.text_summary.samples ?? []).map((sample) => (
            <p className="quote" key={sample}>{sample}</p>
          ))}
        </div>
      </div>
    </section>
  );
}
```

- [ ] **Step 4: Create AnalysisToolRail and HarnessDrawer**

Create `frontend/src/components/AnalysisToolRail.tsx`:

```tsx
import type { AnalysisTool } from "../types/workbench";

export function AnalysisToolRail({
  tools,
  selectedTool,
  onSelectTool,
}: {
  tools: AnalysisTool[];
  selectedTool?: string;
  onSelectTool: (toolKey: string) => void;
}) {
  return (
    <section className="panel toolPanel" id="analysis-tools">
      <div className="panelHeader">
        <h2>适用分析工具</h2>
        <span>{tools.filter((tool) => tool.available).length} 可用</span>
      </div>
      <div className="toolList">
        {tools.map((tool) => (
          <button
            className={tool.tool_key === selectedTool ? "tool active" : "tool"}
            disabled={!tool.available}
            key={tool.tool_key}
            type="button"
            onClick={() => onSelectTool(tool.tool_key)}
          >
            <strong>{tool.display_name}</strong>
            <span>{tool.reason}</span>
          </button>
        ))}
      </div>
    </section>
  );
}
```

Create `frontend/src/components/HarnessDrawer.tsx`:

```tsx
import type { AnswerBundleResponse } from "../types/workbench";

export function HarnessDrawer({
  bundle,
  selectedTool,
}: {
  bundle?: AnswerBundleResponse;
  selectedTool?: string;
}) {
  return (
    <aside className="harnessDrawer" id="harness-drawer">
      <div className="panelHeader">
        <h2>Harness 抽屉</h2>
        <span>{selectedTool ?? "未选择工具"}</span>
      </div>
      <dl className="detailList">
        <dt>分析对象</dt>
        <dd>{bundle?.question.display_name ?? "-"}</dd>
        <dt>Scope</dt>
        <dd>{bundle ? `${bundle.scope.period_key} / ${bundle.scope.sheet_name}` : "-"}</dd>
        <dt>输入范围</dt>
        <dd>月份 × 问卷版本 × 问题节点 × 可选分群</dd>
        <dt>透明字段</dt>
        <dd>Prompt、模型、参数、上下文、输入输出、解析结果、人工覆写</dd>
      </dl>
    </aside>
  );
}
```

- [ ] **Step 5: Create WorkbenchShell**

Create `frontend/src/components/WorkbenchShell.tsx`:

```tsx
import type { ReactNode } from "react";

export function WorkbenchShell({ children }: { children: ReactNode }) {
  return (
    <div className="workbenchShell">
      <aside className="sidebar">
        <div className="brand">NPS Analysis OS</div>
        <nav aria-label="系统导航">
          <a href="#scope">分析工作台</a>
          <a href="#question-browser">问卷治理</a>
          <a href="#answer-bundle">问题组合</a>
          <a href="#analysis-tools">分析节点</a>
          <a href="#harness-drawer">审计抽屉</a>
        </nav>
      </aside>
      <main className="main">{children}</main>
    </div>
  );
}
```

- [ ] **Step 6: Checkpoint**

Run:

```bash
npm run build
```

Expected: may still fail because `App.tsx` is not wired. The expected failure should only be unused/missing import references from `App.tsx`. Resolve in Task 8.

---

### Task 8: Wire App to Generic Workbench

**Files:**
- Modify: `frontend/src/App.tsx`
- Modify: `frontend/src/styles.css`

- [ ] **Step 1: Replace demo App with object-driven state**

Replace `frontend/src/App.tsx` with:

```tsx
import { useEffect, useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  fetchAnswerBundle,
  fetchModules,
  fetchQuestions,
  fetchScopes,
} from "./api";
import { AnalysisToolRail } from "./components/AnalysisToolRail";
import { AnswerBundlePanel } from "./components/AnswerBundlePanel";
import { HarnessDrawer } from "./components/HarnessDrawer";
import { ModuleQuestionBrowser } from "./components/ModuleQuestionBrowser";
import { ScopeBar } from "./components/ScopeBar";
import { WorkbenchShell } from "./components/WorkbenchShell";

function StatusStrip({ loading, error }: { loading: boolean; error: Error | null }) {
  if (loading) return <div className="notice">正在加载 NPS 工作台数据…</div>;
  if (error) return <div className="notice error">接口请求失败：{error.message}</div>;
  return null;
}

export default function App() {
  const [selectedScopeId, setSelectedScopeId] = useState<string>();
  const [selectedModule, setSelectedModule] = useState<string>();
  const [selectedQuestionId, setSelectedQuestionId] = useState<string>();
  const [selectedTool, setSelectedTool] = useState<string>();

  const scopes = useQuery({ queryKey: ["scopes"], queryFn: fetchScopes });

  useEffect(() => {
    if (!selectedScopeId && scopes.data?.length) {
      setSelectedScopeId(scopes.data[0].scope_id);
    }
  }, [selectedScopeId, scopes.data]);

  const modules = useQuery({
    queryKey: ["modules", selectedScopeId],
    queryFn: () => fetchModules(selectedScopeId as string),
    enabled: Boolean(selectedScopeId),
  });

  useEffect(() => {
    if (!selectedModule && modules.data?.length) {
      const product = modules.data.find((module) => module.module_key === "产品体验");
      setSelectedModule((product ?? modules.data[0]).module_key);
    }
  }, [modules.data, selectedModule]);

  const questions = useQuery({
    queryKey: ["questions", selectedScopeId, selectedModule],
    queryFn: () => fetchQuestions(selectedScopeId as string, selectedModule as string),
    enabled: Boolean(selectedScopeId && selectedModule),
  });

  useEffect(() => {
    if (!questions.data?.length) return;
    if (!selectedQuestionId || !questions.data.some((item) => item.question_id === selectedQuestionId)) {
      const scoreQuestion = questions.data.find((question) => question.has_score);
      setSelectedQuestionId((scoreQuestion ?? questions.data[0]).question_id);
    }
  }, [questions.data, selectedQuestionId]);

  const bundle = useQuery({
    queryKey: ["bundle", selectedScopeId, selectedQuestionId],
    queryFn: () => fetchAnswerBundle(selectedScopeId as string, selectedQuestionId as string),
    enabled: Boolean(selectedScopeId && selectedQuestionId),
  });

  useEffect(() => {
    const firstAvailableTool = bundle.data?.available_tools.find((tool) => tool.available);
    if (firstAvailableTool && !selectedTool) {
      setSelectedTool(firstAvailableTool.tool_key);
    }
  }, [bundle.data, selectedTool]);

  const firstError = useMemo(
    () => [scopes.error, modules.error, questions.error, bundle.error].find(Boolean) ?? null,
    [bundle.error, modules.error, questions.error, scopes.error],
  );
  const isLoading = scopes.isLoading || modules.isLoading || questions.isLoading || bundle.isLoading;

  return (
    <WorkbenchShell>
      <ScopeBar
        scopes={scopes.data ?? []}
        selectedScopeId={selectedScopeId}
        onSelectScope={(scopeId) => {
          setSelectedScopeId(scopeId);
          setSelectedModule(undefined);
          setSelectedQuestionId(undefined);
          setSelectedTool(undefined);
        }}
      />
      <StatusStrip loading={isLoading} error={firstError as Error | null} />
      <div className="workbenchGrid">
        <ModuleQuestionBrowser
          modules={modules.data ?? []}
          questions={questions.data ?? []}
          selectedModule={selectedModule}
          selectedQuestionId={selectedQuestionId}
          onSelectModule={(moduleKey) => {
            setSelectedModule(moduleKey);
            setSelectedQuestionId(undefined);
            setSelectedTool(undefined);
          }}
          onSelectQuestion={(questionId) => {
            setSelectedQuestionId(questionId);
            setSelectedTool(undefined);
          }}
        />
        <AnswerBundlePanel bundle={bundle.data} />
        <AnalysisToolRail
          tools={bundle.data?.available_tools ?? []}
          selectedTool={selectedTool}
          onSelectTool={setSelectedTool}
        />
        <HarnessDrawer bundle={bundle.data} selectedTool={selectedTool} />
      </div>
    </WorkbenchShell>
  );
}
```

- [ ] **Step 2: Add layout CSS**

Append to `frontend/src/styles.css`:

```css
.workbenchShell {
  display: grid;
  grid-template-columns: 220px 1fr;
  min-height: 100vh;
}

.scopeBar {
  align-items: center;
  display: flex;
  gap: 12px;
  margin-bottom: 16px;
}

.scopeBar label {
  color: #394657;
  font-size: 14px;
  font-weight: 650;
}

.scopeBar select {
  background: white;
  border: 1px solid #c8d3df;
  border-radius: 6px;
  color: #1f2933;
  padding: 6px 10px;
}

.scopeMeta,
.objectStrip {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.scopeMeta span,
.objectStrip span {
  background: white;
  border: 1px solid #b7c4d1;
  border-radius: 999px;
  color: #425466;
  font-size: 12px;
  padding: 4px 9px;
}

.workbenchGrid {
  display: grid;
  grid-template-columns: minmax(320px, 0.8fr) minmax(420px, 1.2fr) minmax(280px, 0.7fr);
  gap: 16px;
  align-items: start;
}

.browserPanel {
  grid-row: span 2;
}

.moduleTabs,
.questionList,
.toolList {
  display: grid;
  gap: 8px;
}

.tab,
.question,
.tool {
  background: white;
  border: 1px solid #d9e0e7;
  border-radius: 7px;
  color: #1f2933;
  cursor: pointer;
  display: grid;
  gap: 4px;
  padding: 9px 10px;
  text-align: left;
}

.tab.active,
.question.active,
.tool.active {
  border-color: #2f6f9f;
  box-shadow: inset 3px 0 0 #2f6f9f;
}

.tab span,
.question span,
.tool span {
  color: #637083;
  font-size: 12px;
}

.tool:disabled {
  cursor: not-allowed;
  opacity: 0.55;
}

.bundlePanel {
  min-height: 360px;
}

.twoColumns {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
}

.dataRow {
  align-items: center;
  border-bottom: 1px solid #e5ebf0;
  display: grid;
  grid-template-columns: 1fr auto;
  gap: 8px;
  padding: 7px 0;
}

.quote {
  border-left: 3px solid #b7c4d1;
  color: #334155;
  font-size: 13px;
  line-height: 1.6;
  margin: 8px 0 0;
  padding-left: 8px;
}

.harnessDrawer {
  background: white;
  border: 1px solid #d9e0e7;
  border-radius: 8px;
  padding: 16px;
}

@media (max-width: 1100px) {
  .workbenchGrid {
    grid-template-columns: 1fr;
  }

  .browserPanel {
    grid-row: auto;
  }

  .twoColumns {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 760px) {
  .workbenchShell {
    grid-template-columns: 1fr;
  }

  .scopeBar {
    align-items: flex-start;
    flex-direction: column;
  }
}
```

- [ ] **Step 3: Run frontend build**

Run:

```bash
npm run build
```

Expected: build passes.

- [ ] **Step 4: Checkpoint**

Run:

```bash
PYTHONPATH=src $HOME/.base-env/bin/pytest tests/test_workbench_api.py tests/test_workbench_services.py -q
npm run build
```

Expected: backend workbench tests and frontend build pass.

---

### Task 9: Add Generic Evidence and Issue API Skeleton

**Files:**
- Modify: `src/nps_platform/services/workbench.py`
- Modify: `src/nps_platform/api/routes_workbench.py`
- Modify: `tests/test_workbench_api.py`

- [ ] **Step 1: Write failing evidence API test**

Add to `tests/test_workbench_api.py`:

```python
def test_workbench_evidence_api_returns_generic_evidence_set():
    client = TestClient(create_app())
    scope = next(item for item in client.get("/api/scopes").json() if item["period_key"] == "2026-04")

    response = client.get(f"/api/scopes/{scope['scope_id']}/evidence")

    assert response.status_code == 200
    body = response.json()
    assert body["scope"]["scope_id"] == scope["scope_id"]
    assert isinstance(body["evidence"], list)
    assert isinstance(body["issue_candidates"], list)
```

- [ ] **Step 2: Run test to verify failure**

Run:

```bash
PYTHONPATH=src $HOME/.base-env/bin/pytest tests/test_workbench_api.py::test_workbench_evidence_api_returns_generic_evidence_set -q
```

Expected: 404.

- [ ] **Step 3: Implement service method**

Modify `src/nps_platform/services/workbench.py` imports:

```python
from nps_platform.models.analytics import EvidenceItem, IssueCandidate
from nps_platform.models.semantic import AnalysisSubject
from nps_platform.schemas.workbench import EvidenceSetResponse
```

Add method:

```python
    def get_evidence_set(self, scope_id: str) -> EvidenceSetResponse:
        scope = self.get_scope(scope_id)
        with self.session_factory() as session:
            subjects = session.scalars(select(AnalysisSubject)).all()
            evidence_rows = []
            issue_rows = []
            for subject in subjects:
                evidence_rows.extend(
                    [
                        {
                            "subject_key": subject.natural_key,
                            "evidence_type": item.evidence_type,
                            "support_status": item.support_status,
                            "summary": item.summary,
                            "payload": item.payload_json,
                        }
                        for item in session.scalars(
                            select(EvidenceItem).where(EvidenceItem.analysis_subject_id == subject.id)
                        )
                    ]
                )
                issue_rows.extend(
                    [
                        {
                            "subject_key": subject.natural_key,
                            "issue_candidate_id": item.id,
                            "title": item.title,
                            "payload": item.payload_json,
                        }
                        for item in session.scalars(
                            select(IssueCandidate).where(IssueCandidate.analysis_subject_id == subject.id)
                        )
                    ]
                )
        return EvidenceSetResponse(
            scope=scope,
            subject_key=scope.scope_id,
            evidence=evidence_rows,
            issue_candidates=issue_rows,
        )
```

- [ ] **Step 4: Add route**

Modify `src/nps_platform/api/routes_workbench.py` imports:

```python
from nps_platform.schemas.workbench import EvidenceSetResponse
```

Add route:

```python
@router.get("/scopes/{scope_id}/evidence", response_model=EvidenceSetResponse)
def get_evidence_set(scope_id: str) -> EvidenceSetResponse:
    return service().get_evidence_set(scope_id)
```

- [ ] **Step 5: Run test**

Run:

```bash
PYTHONPATH=src $HOME/.base-env/bin/pytest tests/test_workbench_api.py::test_workbench_evidence_api_returns_generic_evidence_set -q
```

Expected: pass.

- [ ] **Step 6: Checkpoint**

Run:

```bash
PYTHONPATH=src $HOME/.base-env/bin/pytest tests/test_workbench_api.py tests/test_workbench_services.py -q
```

Expected: all workbench tests pass.

---

### Task 10: Browser Validation and Final Verification

**Files:**
- No required code files. Save screenshots under `outputs/` if useful.

- [ ] **Step 1: Run full backend tests**

Run:

```bash
PYTHONPATH=src $HOME/.base-env/bin/pytest -q
```

Expected: all tests pass.

- [ ] **Step 2: Run frontend build**

Run:

```bash
npm run build
```

Expected: Vite build passes.

- [ ] **Step 3: Start backend**

Run:

```bash
PYTHONPATH=src $HOME/.base-env/bin/uvicorn nps_platform.api.app:app --host 127.0.0.1 --port 8000
```

Expected: server listens on `http://127.0.0.1:8000`.

- [ ] **Step 4: Start frontend**

Run:

```bash
npm run dev -- --host 127.0.0.1 --port 5174
```

Expected: frontend listens on `http://127.0.0.1:5174`.

- [ ] **Step 5: Validate browser behavior**

Open `http://127.0.0.1:5174/` and verify:

- Scope selector shows `2026-04 / 4月总体`.
- Module list includes `产品体验`, `销售服务`, `交付服务`, `售后服务`, `品牌形象`, and any other modules discovered from DB.
- Selecting `产品体验` shows multiple questions, including `产品体验评分` and `续航补能评分`.
- Selecting a score question updates the answer bundle metrics.
- Selecting an open-text question shows text count and samples.
- Analysis tool rail changes availability based on selected question facts.
- Harness drawer references the selected question and selected tool.
- Console has no errors or warnings.
- Page has no horizontal overflow at desktop and mobile widths.

- [ ] **Step 6: Final checkpoint**

Run:

```bash
PYTHONPATH=src $HOME/.base-env/bin/pytest -q
npm run build
```

Expected: all tests pass and frontend build passes.

---

## Self-Review Checklist

- Spec coverage:
  - Object-driven `scope -> module -> question -> answer_bundle -> evidence` flow is covered by Tasks 1-9.
  - Harness as drawer, not primary page, is covered by Tasks 7-8.
  - No hard-coded 续航补能 frontend path is covered by Tasks 6-8.
  - Generic DB-backed API replacing demo endpoints is covered by Tasks 2-5 and Task 9.
  - Browser/system validation is covered by Task 10.
- Known intentional deferrals:
  - Cross-month question evolution tables are specified but not implemented in Phase 2.
  - Full LLM rerun/edit Prompt workflow is exposed as Harness drawer skeleton but not implemented in Phase 2.
  - Full driver/causal model execution remains future work; Phase 2 only declares availability and preserves API space.
- Placeholder scan:
  - No placeholder markers or vague implementation steps remain in this plan.
- Type consistency:
  - Backend schema names and frontend type names match: `ScopeSummary`, `ModuleSummary`, `QuestionSummary`, `AnswerBundleResponse`, `AnalysisTool`.
