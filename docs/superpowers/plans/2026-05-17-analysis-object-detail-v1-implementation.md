# Analysis Object Detail V1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add an analysis-object detail capability that lets users click a board drilldown object and see its score/choice/text bundle, driver diagnostics, semantic summary, evidence, and Harness entry in the current vertical analysis flow.

**Architecture:** Backend adds one object-detail service and API that reuses existing month/object/bundle/evidence/driver/LLM helpers. Frontend adds typed fetchers and a detail panel embedded in `BoardWorkbenchPage`, preserving the single-column flow and avoiding new standalone tool pages.

**Tech Stack:** FastAPI, SQLAlchemy, Pydantic, scipy/sklearn driver suite, React, TypeScript, Vite, ECharts/AG Grid existing components.

---

## File Structure

- Modify `src/nps_platform/schemas/workbench.py`
  - Add `AnalysisAvailability`, `DriverResultSummary`, `SemanticSummary`, `HarnessLink`, and `AnalysisObjectDetailResponse`.
- Create `src/nps_platform/services/analysis_details.py`
  - Build analysis object detail for a month and object id.
  - Reuse `WorkbenchService.get_answer_bundle`.
  - Run `run_driver_suite` when enough scores exist.
  - Build subjective unit preview and find matching LLM task if present.
- Modify `src/nps_platform/api/routes_workbench.py`
  - Add `GET /api/months/{period_key}/analysis-objects/{object_id}/detail`.
- Modify `tests/test_workbench_api.py`
  - Add detail API tests for `续航补能评分`.
- Modify `frontend/src/types/workbench.ts`
  - Add detail response types.
- Modify `frontend/src/api.ts`
  - Add `fetchAnalysisObjectDetail`.
- Create `frontend/src/components/AnalysisObjectDetailPanel.tsx`
  - Render answer bundle, driver result, semantic summary, evidence summary, and Harness CTA.
- Modify `frontend/src/components/BoardWorkbenchPage.tsx`
  - Track selected detail object through props/state from `App`.
  - Render detail panel between drilldown grid and board reference chart.
- Modify `frontend/src/App.tsx`
  - Fetch detail when a non-board object is selected.
  - Open Harness from detail when available.
- Modify `frontend/src/styles.css`
  - Add detail panel styles.

## Task 1: Backend Detail Schema And API

**Files:**
- Modify: `src/nps_platform/schemas/workbench.py`
- Create: `src/nps_platform/services/analysis_details.py`
- Modify: `src/nps_platform/api/routes_workbench.py`
- Modify: `tests/test_workbench_api.py`

- [ ] **Step 1: Add failing API test**

Add this test to `tests/test_workbench_api.py`:

```python
def test_analysis_object_detail_api_returns_bundle_driver_semantic_and_harness():
    client = TestClient(create_app())
    period_key = client.get("/api/months").json()[0]["period_key"]
    objects = client.get(f"/api/months/{period_key}/analysis-objects").json()
    detail_object = next(item for item in objects if item["display_name"] == "续航补能评分")

    response = client.get(
        f"/api/months/{period_key}/analysis-objects/{detail_object['object_id']}/detail"
    )

    assert response.status_code == 200
    body = response.json()
    assert body["period_key"] == period_key
    assert body["object"]["display_name"] == "续航补能评分"
    assert body["answer_bundle"]["question"]["display_name"] == "续航补能评分"
    assert "available" in body["driver_result"]
    assert "available" in body["semantic_summary"]
    assert "evidence" in body["evidence_set"]
    assert "transparent_fields" in body["harness"]
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
PYTHONPATH=src $HOME/.base-env/bin/pytest tests/test_workbench_api.py::test_analysis_object_detail_api_returns_bundle_driver_semantic_and_harness -q
```

Expected: fails with 404 or schema import error because the endpoint does not exist.

- [ ] **Step 3: Add schema classes**

In `src/nps_platform/schemas/workbench.py`, add:

```python
class AnalysisAvailability(BaseModel):
    available: bool
    reason: str | None = None


class DriverResultSummary(BaseModel):
    available: bool
    reason: str | None = None
    target_question_id: str | None = None
    target_display_name: str | None = None
    feature_count: int = 0
    result: dict[str, Any] | None = None


class SemanticSummary(BaseModel):
    available: bool
    reason: str | None = None
    unit: dict[str, Any] | None = None
    llm_task_id: str | None = None
    item_count: int = 0
    themes: list[dict[str, Any]]


class HarnessLink(BaseModel):
    available: bool
    reason: str | None = None
    llm_task_id: str | None = None
    transparent_fields: list[str]
    context: dict[str, Any]


class AnalysisObjectDetailResponse(BaseModel):
    period_key: str
    object: AnalysisObjectSummary
    answer_bundle: AnswerBundleResponse
    driver_result: DriverResultSummary
    semantic_summary: SemanticSummary
    evidence_set: EvidenceSetResponse
    harness: HarnessLink
```

- [ ] **Step 4: Create detail service**

Create `src/nps_platform/services/analysis_details.py` implementing `AnalysisDetailService.get_detail(period_key, object_id)`.

Required behavior:

- Find the selected object from `AnalysisObjectService.list_objects(period_key)`.
- Build `scope_id` as `{survey_version_id}:month:{period_key}` from the selected `QuestionNode`.
- Reuse `WorkbenchService.get_answer_bundle(scope_id, object.question_id)`.
- Run driver result with current month response ids when possible.
- Build semantic unit from current object text samples when text exists.
- Attach existing evidence set from `WorkbenchService.get_evidence_set(scope_id)`.
- Return `HarnessLink` with `llm_task_id` if a matching task exists, otherwise transparent context and reason.

- [ ] **Step 5: Add route**

In `src/nps_platform/api/routes_workbench.py`, import the new schema and service, add a service factory, and add:

```python
@router.get(
    "/months/{period_key}/analysis-objects/{object_id}/detail",
    response_model=AnalysisObjectDetailResponse,
)
def get_analysis_object_detail(period_key: str, object_id: str) -> AnalysisObjectDetailResponse:
    try:
        return analysis_detail_service().get_detail(period_key, object_id)
    except ValueError as exc:
        raise not_found(exc) from exc
```

- [ ] **Step 6: Run backend tests**

Run:

```bash
PYTHONPATH=src $HOME/.base-env/bin/pytest tests/test_workbench_api.py::test_analysis_object_detail_api_returns_bundle_driver_semantic_and_harness -q
PYTHONPATH=src $HOME/.base-env/bin/pytest tests/test_driver_suite.py tests/test_subjective_pipeline.py -q
```

Expected: all selected tests pass.

- [ ] **Step 7: Commit**

```bash
git add src/nps_platform/schemas/workbench.py src/nps_platform/services/analysis_details.py src/nps_platform/api/routes_workbench.py tests/test_workbench_api.py
git commit -m "feat: add analysis object detail api"
```

## Task 2: Frontend Types, API, And Detail Panel

**Files:**
- Modify: `frontend/src/types/workbench.ts`
- Modify: `frontend/src/api.ts`
- Create: `frontend/src/components/AnalysisObjectDetailPanel.tsx`
- Modify: `frontend/src/styles.css`

- [ ] **Step 1: Add frontend types**

Add TypeScript types matching the backend response:

```ts
export type DriverResultSummary = {
  available: boolean;
  reason?: string | null;
  target_question_id?: string | null;
  target_display_name?: string | null;
  feature_count: number;
  result?: Record<string, unknown> | null;
};

export type SemanticSummary = {
  available: boolean;
  reason?: string | null;
  unit?: Record<string, unknown> | null;
  llm_task_id?: string | null;
  item_count: number;
  themes: Array<Record<string, unknown>>;
};

export type HarnessLink = {
  available: boolean;
  reason?: string | null;
  llm_task_id?: string | null;
  transparent_fields: string[];
  context: Record<string, unknown>;
};

export type AnalysisObjectDetailResponse = {
  period_key: string;
  object: AnalysisObjectSummary;
  answer_bundle: AnswerBundleResponse;
  driver_result: DriverResultSummary;
  semantic_summary: SemanticSummary;
  evidence_set: EvidenceSetResponse;
  harness: HarnessLink;
};
```

- [ ] **Step 2: Add API fetcher**

Add to `frontend/src/api.ts`:

```ts
export function fetchAnalysisObjectDetail(periodKey: string, objectId: string) {
  return fetchJson<AnalysisObjectDetailResponse>(
    `/api/months/${encodeURIComponent(periodKey)}/analysis-objects/${encodeURIComponent(objectId)}/detail`,
    "Failed to fetch analysis object detail",
  );
}
```

- [ ] **Step 3: Create detail panel component**

Create `frontend/src/components/AnalysisObjectDetailPanel.tsx`:

- Accept `detail`, `loading`, `error`, and `onOpenHarness`.
- Show empty state when no detail object is selected.
- Show score metrics, choices, text samples, driver diagnostics, semantic themes, evidence, issue candidates.
- Keep content in a single panel and vertical stack.

- [ ] **Step 4: Add CSS**

Add compact classes for:

- `.analysis-detail-grid`
- `.analysis-detail-section`
- `.analysis-detail-list`
- `.analysis-detail-actions`
- `.analysis-status`

- [ ] **Step 5: Run frontend build**

Run:

```bash
cd frontend
npm run build
```

Expected: build passes.

- [ ] **Step 6: Commit**

```bash
git add frontend/src/types/workbench.ts frontend/src/api.ts frontend/src/components/AnalysisObjectDetailPanel.tsx frontend/src/styles.css
git commit -m "feat: add analysis object detail panel"
```

## Task 3: Wire Detail Panel Into Board Workbench

**Files:**
- Modify: `frontend/src/App.tsx`
- Modify: `frontend/src/components/BoardWorkbenchPage.tsx`

- [ ] **Step 1: Add App state**

Add state for:

- `selectedDetailObjectId`
- `analysisDetail`
- `analysisDetailLoading`
- `analysisDetailError`
- `harnessDrawerOpen`
- `harnessTrace`

- [ ] **Step 2: Fetch detail when non-board object is selected**

Update `handleSelectObject`:

- If selected object is board, preserve current board behavior.
- If selected object is not board, set selected detail object and fetch detail for current month.

- [ ] **Step 3: Pass detail props to BoardWorkbenchPage**

Extend `BoardWorkbenchPageProps` with:

- `selectedDetailObjectId`
- `detail`
- `detailLoading`
- `detailError`
- `onOpenHarness`

- [ ] **Step 4: Render detail panel**

In `BoardWorkbenchPage`, render `AnalysisObjectDetailPanel` between the drilldown grid panel and board reference chart.

- [ ] **Step 5: Open Harness from detail**

If detail has `harness.llm_task_id`, fetch `/api/harness/llm-tasks/{task_id}` then open `HarnessDrawer`.

If no task id exists, open `HarnessDrawer` with bundle/tool context and no active trace.

- [ ] **Step 6: Run frontend build**

Run:

```bash
cd frontend
npm run build
```

Expected: build passes.

- [ ] **Step 7: Commit**

```bash
git add frontend/src/App.tsx frontend/src/components/BoardWorkbenchPage.tsx
git commit -m "feat: wire analysis detail into board workbench"
```

## Task 4: Verification

**Files:**
- No source changes expected unless validation finds a bug.

- [ ] **Step 1: Run targeted backend tests**

```bash
PYTHONPATH=src $HOME/.base-env/bin/pytest tests/test_workbench_api.py::test_analysis_object_detail_api_returns_bundle_driver_semantic_and_harness tests/test_driver_suite.py tests/test_subjective_pipeline.py -q
```

Expected: pass.

- [ ] **Step 2: Run frontend build**

```bash
cd frontend
npm run build
```

Expected: pass with only Vite chunk warning.

- [ ] **Step 3: Verify API manually**

Use curl to fetch a `续航补能评分` object detail for `2025-09`; confirm JSON includes:

- `answer_bundle`
- `driver_result`
- `semantic_summary`
- `evidence_set`
- `harness`

- [ ] **Step 4: Browser validation**

Open `http://127.0.0.1:5175/`:

- Navigate to board workbench.
- Select `产品体验评分`.
- Click `续航补能评分`.
- Confirm detail panel appears.
- Confirm Harness button opens drawer.
- Confirm no page-level horizontal overflow.
- Confirm no mojibake or runtime errors.

## Self-Review Checklist

- Spec coverage: Covers object detail, answer bundle, driver, semantic summary, evidence, Harness, frontend integration, and validation.
- Placeholder scan: No TODO/TBD placeholders.
- Type consistency: Backend/Frontend response types share the same field names.
- Scope check: Real LLM rerun, prompt editing, and cross-month trend are explicitly out of scope.
