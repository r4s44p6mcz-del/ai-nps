# Semantic Run V1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add an embedded semantic-analysis run action for one analysis object and one month, persist the LLM run ledger, and expose the latest run through Harness.

**Architecture:** Backend adds a semantic run service and route that reuse analysis object detail traversal to find the related open-text question, build a one-month-one-question payload, call either fake or DeepSeek JSON providers, and persist Pipeline/LLM records. Frontend adds a button in `AnalysisObjectDetailPanel` that triggers the run, refreshes detail, and opens Harness for the resulting task.

**Tech Stack:** FastAPI, SQLAlchemy, Pydantic, httpx, PostgreSQL, React, TypeScript, Vite.

---

## File Structure

- Modify `src/nps_platform/schemas/workbench.py`
  - Add `SemanticRunRequest` and `SemanticRunResponse`.
- Modify `src/nps_platform/llm/providers.py`
  - Add provider protocol, fake JSON provider, DeepSeek JSON provider, provider resolver, and explicit provider configuration errors.
- Create `src/nps_platform/llm/semantic_parser.py`
  - Normalize model JSON into the automotive NPS semantic output contract while preserving full fields.
- Create `src/nps_platform/services/semantic_runs.py`
  - Build semantic run unit, persist model/prompt/pipeline/task/raw output/extractions, and return response.
- Modify `src/nps_platform/api/routes_workbench.py`
  - Add `POST /api/months/{period_key}/analysis-objects/{object_id}/semantic-runs`.
- Modify `tests/test_llm_harness.py`
  - Add provider tests for fake JSON and DeepSeek missing API key.
- Modify `tests/test_workbench_api.py`
  - Add API tests for fake semantic run and dry-run.
- Modify `frontend/src/types/workbench.ts`
  - Add semantic run request/response types.
- Modify `frontend/src/api.ts`
  - Add `runAnalysisObjectSemantic`.
- Modify `frontend/src/components/AnalysisObjectDetailPanel.tsx`
  - Add run button, disabled state, running state, and callback props.
- Modify `frontend/src/components/BoardWorkbenchPage.tsx`
  - Pass semantic run state/callback.
- Modify `frontend/src/App.tsx`
  - Execute semantic run, refresh detail, load Harness trace.
- Modify `frontend/src/styles.css`
  - Add compact semantic action styles.

## Task 1: Backend Schema And API Tests

**Files:**
- Modify: `src/nps_platform/schemas/workbench.py`
- Modify: `tests/test_workbench_api.py`

- [ ] **Step 1: Add failing API tests**

Append these tests to `tests/test_workbench_api.py`:

```python
def test_analysis_object_semantic_run_api_creates_fake_task_and_harness_trace():
    client = TestClient(create_app())
    period_key = client.get("/api/months").json()[0]["period_key"]
    objects = client.get(f"/api/months/{period_key}/analysis-objects").json()
    detail_object = next(item for item in objects if item["display_name"] == "续航补能评分")

    response = client.post(
        f"/api/months/{period_key}/analysis-objects/{detail_object['object_id']}/semantic-runs",
        json={"provider": "fake", "max_samples": 5},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "completed"
    assert body["dry_run"] is False
    assert body["semantic_question_name"] == "续航补能不满意原因"
    assert body["text_count"] > 0
    assert body["input_sample_count"] == 5
    assert body["parsed_item_count"] == 5
    assert body["task_id"]
    assert body["raw_output_id"]

    trace_response = client.get(f"/api/harness/llm-tasks/{body['task_id']}")
    assert trace_response.status_code == 200
    trace = trace_response.json()
    assert trace["task_id"] == body["task_id"]
    assert trace["raw_output"]["items"]
    assert trace["parsed_output"]["item_count"] == 5


def test_analysis_object_semantic_run_api_dry_run_skips_raw_output():
    client = TestClient(create_app())
    period_key = client.get("/api/months").json()[0]["period_key"]
    objects = client.get(f"/api/months/{period_key}/analysis-objects").json()
    detail_object = next(item for item in objects if item["display_name"] == "续航补能评分")

    response = client.post(
        f"/api/months/{period_key}/analysis-objects/{detail_object['object_id']}/semantic-runs",
        json={"provider": "fake", "dry_run": True, "max_samples": 3},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "dry_run"
    assert body["dry_run"] is True
    assert body["input_sample_count"] == 3
    assert body["parsed_item_count"] == 0
    assert body["raw_output_id"] is None

    trace_response = client.get(f"/api/harness/llm-tasks/{body['task_id']}")
    assert trace_response.status_code == 200
    trace = trace_response.json()
    assert trace["raw_output_id"] is None
    assert trace["raw_output_count"] == 0
```

- [ ] **Step 2: Run tests to verify failure**

Run:

```bash
PYTHONPATH=src $HOME/.base-env/bin/pytest tests/test_workbench_api.py::test_analysis_object_semantic_run_api_creates_fake_task_and_harness_trace tests/test_workbench_api.py::test_analysis_object_semantic_run_api_dry_run_skips_raw_output -q
```

Expected: both tests fail with `404 Not Found`.

- [ ] **Step 3: Add schema classes**

Add to `src/nps_platform/schemas/workbench.py` near the existing detail schemas:

```python
class SemanticRunRequest(BaseModel):
    dry_run: bool = False
    max_samples: int = 80
    provider: str | None = None
    model_name: str | None = None


class SemanticRunResponse(BaseModel):
    task_id: str
    run_id: str
    raw_output_id: str | None = None
    period_key: str
    analysis_object_id: str
    semantic_question_id: str
    semantic_question_name: str
    status: str
    dry_run: bool
    text_count: int
    input_sample_count: int
    parsed_item_count: int
    provider: str
    model_name: str
    harness_trace_url: str
    warnings: list[str]
```

## Task 2: Provider Layer

**Files:**
- Modify: `src/nps_platform/llm/providers.py`
- Modify: `tests/test_llm_harness.py`

- [ ] **Step 1: Add provider tests**

Append to `tests/test_llm_harness.py`:

```python
import pytest

from nps_platform.config import Settings
from nps_platform.llm.providers import (
    DeepSeekJsonLlmProvider,
    FakeJsonLlmProvider,
    LlmProviderConfigurationError,
    resolve_json_provider,
)


def test_fake_json_provider_returns_items_dict():
    provider = FakeJsonLlmProvider(model_name="fake-semantic-v1")
    output = provider.run_json(
        prompt=SUBJECTIVE_SEMANTIC_PROMPT_V1,
        payload={
            "period_key": "2025-09",
            "question_name": "续航补能不满意原因",
            "texts": ["高速续航打折", "充电速度慢"],
        },
    )

    assert provider.provider == "fake"
    assert provider.model_name == "fake-semantic-v1"
    assert len(output["items"]) == 2
    assert output["items"][0]["theme"] == "续航补能"


def test_resolve_deepseek_provider_requires_api_key(monkeypatch):
    monkeypatch.setenv("DEFAULT_LLM_PROVIDER", "deepseek")
    monkeypatch.setenv("DEEPSEEK_API_KEY", "")
    settings = Settings(_env_file=None)

    with pytest.raises(LlmProviderConfigurationError, match="DEEPSEEK_API_KEY"):
        resolve_json_provider(settings, provider_name="deepseek")


def test_resolve_json_provider_rejects_unknown_provider(monkeypatch):
    settings = Settings(_env_file=None)

    with pytest.raises(LlmProviderConfigurationError, match="Unsupported LLM provider"):
        resolve_json_provider(settings, provider_name="unknown")


def test_deepseek_provider_builds_openai_compatible_payload(monkeypatch):
    settings = Settings(_env_file=None)
    provider = DeepSeekJsonLlmProvider(
        api_key="key",
        base_url="https://example.test",
        model_name="deepseek-v4",
        timeout_seconds=1,
    )

    payload = provider.build_request_payload(
        prompt="system prompt",
        payload={"texts": ["a"]},
        response_format=True,
    )

    assert payload["model"] == "deepseek-v4"
    assert payload["temperature"] == 0
    assert payload["response_format"] == {"type": "json_object"}
    assert payload["messages"][0]["role"] == "system"
    assert payload["messages"][1]["role"] == "user"
```

- [ ] **Step 2: Run provider tests to verify failure**

Run:

```bash
PYTHONPATH=src $HOME/.base-env/bin/pytest tests/test_llm_harness.py::test_fake_json_provider_returns_items_dict tests/test_llm_harness.py::test_resolve_deepseek_provider_requires_api_key tests/test_llm_harness.py::test_resolve_json_provider_rejects_unknown_provider tests/test_llm_harness.py::test_deepseek_provider_builds_openai_compatible_payload -q
```

Expected: import errors because these classes do not exist yet.

- [ ] **Step 3: Implement provider classes**

In `src/nps_platform/llm/providers.py`, keep `FakeLlmProvider` for existing tests and add:

```python
from __future__ import annotations

import json
from typing import Any, Protocol

import httpx

from nps_platform.config import Settings
from nps_platform.schemas.llm import LlmTaskInput, LlmSemanticOutput, SemanticItem


class LlmProviderConfigurationError(ValueError):
    pass


class LlmProviderCallError(RuntimeError):
    pass


class JsonLlmProvider(Protocol):
    provider: str
    model_name: str

    def run_json(self, *, prompt: str, payload: dict[str, Any]) -> dict[str, Any]:
        ...


class FakeJsonLlmProvider:
    provider = "fake"

    def __init__(self, model_name: str = "fake-rule-provider"):
        self.model_name = model_name

    def run_json(self, *, prompt: str, payload: dict[str, Any]) -> dict[str, Any]:
        task = LlmTaskInput(
            task_key=str(payload.get("unit_key") or "fake"),
            period_key=str(payload.get("period_key") or ""),
            sheet_name=str(payload.get("sheet_name") or ""),
            question_name=str(payload.get("question_name") or ""),
            texts=[str(text) for text in payload.get("texts", [])],
            prompt_template=prompt,
            model_params={},
        )
        return FakeLlmProvider().run(task).model_dump()


class DeepSeekJsonLlmProvider:
    provider = "deepseek"

    def __init__(
        self,
        *,
        api_key: str,
        base_url: str,
        model_name: str,
        timeout_seconds: int = 120,
    ):
        if not api_key:
            raise LlmProviderConfigurationError("DEEPSEEK_API_KEY is required for deepseek provider")
        if not base_url:
            raise LlmProviderConfigurationError("DEEPSEEK_BASE_URL is required for deepseek provider")
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.model_name = model_name
        self.timeout_seconds = timeout_seconds

    def build_request_payload(
        self,
        *,
        prompt: str,
        payload: dict[str, Any],
        response_format: bool,
    ) -> dict[str, Any]:
        request_payload = {
            "model": self.model_name,
            "messages": [
                {"role": "system", "content": prompt},
                {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
            ],
            "temperature": 0,
        }
        if response_format:
            request_payload["response_format"] = {"type": "json_object"}
        return request_payload

    def run_json(self, *, prompt: str, payload: dict[str, Any]) -> dict[str, Any]:
        raw = self._post(prompt=prompt, payload=payload, response_format=True)
        try:
            return self._parse_response(raw)
        except LlmProviderCallError:
            raw = self._post(prompt=prompt, payload=payload, response_format=False)
            return self._parse_response(raw)

    def _post(self, *, prompt: str, payload: dict[str, Any], response_format: bool) -> dict[str, Any]:
        try:
            response = httpx.post(
                f"{self.base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                json=self.build_request_payload(
                    prompt=prompt,
                    payload=payload,
                    response_format=response_format,
                ),
                timeout=self.timeout_seconds,
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPError as exc:
            raise LlmProviderCallError(str(exc)) from exc

    @staticmethod
    def _parse_response(raw: dict[str, Any]) -> dict[str, Any]:
        try:
            content = raw["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise LlmProviderCallError("DeepSeek response missing choices[0].message.content") from exc
        try:
            parsed = json.loads(content)
        except json.JSONDecodeError as exc:
            raise LlmProviderCallError("DeepSeek response content is not valid JSON") from exc
        if not isinstance(parsed, dict):
            raise LlmProviderCallError("DeepSeek JSON response must be an object")
        return parsed


def resolve_json_provider(
    settings: Settings,
    *,
    provider_name: str | None = None,
    model_name: str | None = None,
) -> JsonLlmProvider:
    provider = (provider_name or settings.default_llm_provider or "fake").lower()
    if provider == "fake":
        return FakeJsonLlmProvider(model_name=model_name or "fake-rule-provider")
    if provider == "deepseek":
        return DeepSeekJsonLlmProvider(
            api_key=settings.deepseek_api_key,
            base_url=settings.deepseek_base_url,
            model_name=model_name or settings.deepseek_model,
        )
    raise LlmProviderConfigurationError(f"Unsupported LLM provider: {provider}")
```

- [ ] **Step 4: Run provider tests**

Run:

```bash
PYTHONPATH=src $HOME/.base-env/bin/pytest tests/test_llm_harness.py -q
```

Expected: all tests in `test_llm_harness.py` pass.

- [ ] **Step 5: Commit provider layer**

```bash
git add src/nps_platform/llm/providers.py tests/test_llm_harness.py
git commit -m "feat: add json llm providers"
```

## Task 3: Semantic Run Service And Route

**Files:**
- Create: `src/nps_platform/llm/semantic_parser.py`
- Create: `src/nps_platform/services/semantic_runs.py`
- Modify: `src/nps_platform/api/routes_workbench.py`
- Modify: `src/nps_platform/schemas/workbench.py`
- Modify: `tests/test_workbench_api.py`

- [ ] **Step 1: Add semantic parser**

Create `src/nps_platform/llm/semantic_parser.py`:

```python
from __future__ import annotations

from typing import Any

REQUIRED_SEMANTIC_FIELDS = {
    "text",
    "theme",
    "subtheme",
    "affected_object",
    "journey_stage",
    "sentiment",
    "severity",
    "user_need",
    "evidence_span",
    "suggested_action_seed",
    "confidence",
    "taxonomy_status",
}


class SemanticParseError(ValueError):
    pass


def parse_automotive_semantic_output(raw_output: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(raw_output, dict):
        raise SemanticParseError("LLM raw output must be a JSON object")
    raw_items = raw_output.get("items")
    if not isinstance(raw_items, list):
        raise SemanticParseError("LLM raw output must contain list field: items")

    items = [
        _normalize_item(item)
        for item in raw_items
        if isinstance(item, dict)
    ]
    return {"items": items, "item_count": len(items)}


def _normalize_item(item: dict[str, Any]) -> dict[str, Any]:
    missing_fields = sorted(
        field for field in REQUIRED_SEMANTIC_FIELDS if _is_missing(item.get(field))
    )
    confidence, confidence_invalid = _confidence(item.get("confidence"))
    normalized = {
        "text": _string(item.get("text")),
        "theme": _string(item.get("theme")),
        "subtheme": _string(item.get("subtheme")),
        "affected_object": _string(item.get("affected_object")),
        "journey_stage": _string(item.get("journey_stage")),
        "sentiment": _string(item.get("sentiment") or "neutral"),
        "severity": _string(item.get("severity") or "medium"),
        "user_need": _string(item.get("user_need")),
        "evidence_span": _string(item.get("evidence_span") or item.get("evidence_text")),
        "suggested_action_seed": _string(item.get("suggested_action_seed")),
        "confidence": confidence,
        "taxonomy_status": _string(item.get("taxonomy_status") or "review_required"),
        "missing_fields": missing_fields,
        "needs_review": bool(missing_fields) or confidence_invalid or confidence < 0.6,
    }
    return normalized


def _is_missing(value: Any) -> bool:
    return value is None or (isinstance(value, str) and not value.strip())


def _string(value: Any) -> str:
    return "" if value is None else str(value).strip()


def _confidence(value: Any) -> tuple[float, bool]:
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return 0.0, True
    if parsed < 0:
        return 0.0, True
    if parsed > 1:
        return 1.0, True
    return parsed, False
```

- [ ] **Step 2: Implement semantic run service**

Create `src/nps_platform/services/semantic_runs.py` with:

```python
from __future__ import annotations

from datetime import datetime
from time import perf_counter
from typing import Any

from sqlalchemy import select

from nps_platform.config import Settings
from nps_platform.db import make_session_factory
from nps_platform.llm.prompts import SUBJECTIVE_SEMANTIC_PROMPT_V1
from nps_platform.llm.providers import (
    LlmProviderCallError,
    resolve_json_provider,
)
from nps_platform.llm.semantic_parser import (
    SemanticParseError,
    parse_automotive_semantic_output,
)
from nps_platform.models.ai import (
    LlmRawOutput,
    LlmTask,
    ModelRegistry,
    PipelineDefinition,
    PipelineNodeDefinition,
    PipelineNodeRun,
    PipelineRun,
    PromptTemplate,
    SemanticExtraction,
)
from nps_platform.models.core import QuestionNode
from nps_platform.schemas.workbench import SemanticRunRequest, SemanticRunResponse
from nps_platform.services.analysis_details import AnalysisDetailService
from nps_platform.services.bundles import text_summary


class SemanticRunValidationError(ValueError):
    pass


class SemanticRunService:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.session_factory = make_session_factory(settings.database_url)
        self.detail_service = AnalysisDetailService(settings.database_url)

    def run(
        self,
        *,
        period_key: str,
        object_id: str,
        request: SemanticRunRequest,
    ) -> SemanticRunResponse:
        max_samples = self._max_samples(request.max_samples)
        with self.session_factory() as session:
            selected_object = self.detail_service._selected_object(period_key, object_id)
            object_node = session.get(QuestionNode, selected_object.question_id)
            if object_node is None:
                raise ValueError(f"Unknown analysis object: {object_id}")
            response_select = self.detail_service._response_id_select(
                object_node.survey_version_id,
                period_key,
            )
            semantic_node = self.detail_service._semantic_node(session, object_node, response_select)
            if semantic_node is None:
                raise SemanticRunValidationError("当前对象无法沿问卷结构找到可分析的主观题。")

            text_result = text_summary(
                session,
                semantic_node.id,
                sample_size=max_samples,
                response_id_select=response_select,
            )
            if text_result.count == 0:
                raise SemanticRunValidationError("当前主观题没有有效文本。")

            provider = resolve_json_provider(
                self.settings,
                provider_name=request.provider,
                model_name=request.model_name,
            )
            model = self._model_registry(session, provider.provider, provider.model_name)
            prompt = self._prompt_template(session)
            pipeline = self._pipeline_definition(session)
            pipeline_run = PipelineRun(pipeline_id=pipeline.id, status="running")
            session.add(pipeline_run)
            session.flush()
            node_run = PipelineNodeRun(
                pipeline_run_id=pipeline_run.id,
                node_key="subjective_llm_semantic",
                status="dry_run" if request.dry_run else "running",
                payload_json={"period_key": period_key, "analysis_object_id": object_id},
            )
            session.add(node_run)
            session.flush()

            payload = {
                "unit_key": f"{period_key}:{semantic_node.id}",
                "period_key": period_key,
                "survey_version_id": object_node.survey_version_id,
                "analysis_object_id": selected_object.object_id,
                "analysis_object_name": selected_object.display_name,
                "question_id": semantic_node.id,
                "question_name": semantic_node.display_name,
                "texts": text_result.samples,
                "input_policy": {
                    "principle": "one_month_one_open_question",
                    "max_samples": max_samples,
                },
            }
            task = LlmTask(
                pipeline_node_run_id=node_run.id,
                task_key=(
                    f"{period_key}:{object_node.survey_version_id}:{semantic_node.id}:"
                    f"subjective_semantic:v1:{datetime.utcnow().isoformat()}"
                ),
                input_scope_json=payload,
                prompt_template_id=prompt.id,
                model_id=model.id,
                max_concurrency=self.settings.llm_max_concurrency,
                batch_size=self.settings.llm_batch_size,
                status="dry_run" if request.dry_run else "running",
            )
            session.add(task)
            session.flush()

            raw_output_id = None
            parsed_item_count = 0
            warnings: list[str] = []
            if request.dry_run:
                pipeline_run.status = "dry_run"
                node_run.status = "dry_run"
                task.status = "dry_run"
            else:
                started = perf_counter()
                try:
                    raw_output = provider.run_json(prompt=prompt.template_text, payload=payload)
                    parsed = parse_automotive_semantic_output(raw_output)
                    task.status = "completed"
                    node_run.status = "completed"
                    pipeline_run.status = "completed"
                except SemanticParseError as exc:
                    raw_output = raw_output if "raw_output" in locals() else {"items": []}
                    parsed = {"items": [], "item_count": 0}
                    task.status = "failed_parse"
                    node_run.status = "failed_parse"
                    pipeline_run.status = "failed_parse"
                    warnings.append(str(exc))
                except LlmProviderCallError as exc:
                    raw_output = {"error": str(exc), "items": []}
                    parsed = {"items": [], "item_count": 0}
                    task.status = "failed_model_call"
                    node_run.status = "failed_model_call"
                    pipeline_run.status = "failed_model_call"
                    warnings.append(str(exc))
                raw = LlmRawOutput(
                    llm_task_id=task.id,
                    raw_input_json=payload,
                    raw_output_json=raw_output,
                    latency_ms=(perf_counter() - started) * 1000,
                )
                session.add(raw)
                session.flush()
                raw_output_id = raw.id
                for item in parsed["items"]:
                    session.add(
                        SemanticExtraction(
                            llm_raw_output_id=raw.id,
                            answer_text_id=None,
                            extraction_json=item,
                            confidence=float(item.get("confidence") or 0),
                        )
                    )
                parsed_item_count = parsed["item_count"]

            response = SemanticRunResponse(
                task_id=task.id,
                run_id=pipeline_run.id,
                raw_output_id=raw_output_id,
                period_key=period_key,
                analysis_object_id=object_id,
                semantic_question_id=semantic_node.id,
                semantic_question_name=semantic_node.display_name,
                status=task.status,
                dry_run=request.dry_run,
                text_count=text_result.count,
                input_sample_count=len(text_result.samples),
                parsed_item_count=parsed_item_count,
                provider=provider.provider,
                model_name=provider.model_name,
                harness_trace_url=f"/api/harness/llm-tasks/{task.id}",
                warnings=warnings,
            )
            session.commit()
            return response

    @staticmethod
    def _max_samples(value: int) -> int:
        return min(500, max(1, value))

    def _model_registry(self, session, provider: str, model_name: str) -> ModelRegistry:
        model = session.scalar(
            select(ModelRegistry)
            .where(ModelRegistry.provider == provider)
            .where(ModelRegistry.model_name == model_name)
            .limit(1)
        )
        if model is not None:
            return model
        model = ModelRegistry(
            provider=provider,
            model_name=model_name,
            capability_json={
                "base_url": self.settings.deepseek_base_url if provider == "deepseek" else None,
                "api_key_configured": bool(self.settings.deepseek_api_key) if provider == "deepseek" else False,
                "max_concurrency": self.settings.llm_max_concurrency,
                "batch_size": self.settings.llm_batch_size,
            },
        )
        session.add(model)
        session.flush()
        return model

    @staticmethod
    def _prompt_template(session) -> PromptTemplate:
        prompt = session.scalar(
            select(PromptTemplate)
            .where(PromptTemplate.prompt_key == "subjective_semantic")
            .where(PromptTemplate.version == "v1")
            .limit(1)
        )
        if prompt is not None:
            return prompt
        prompt = PromptTemplate(
            prompt_key="subjective_semantic",
            version="v1",
            template_text=SUBJECTIVE_SEMANTIC_PROMPT_V1.strip(),
            output_schema_json={"top_level": "items"},
        )
        session.add(prompt)
        session.flush()
        return prompt

    @staticmethod
    def _pipeline_definition(session) -> PipelineDefinition:
        pipeline = session.scalar(
            select(PipelineDefinition)
            .where(PipelineDefinition.pipeline_key == "analysis_object_semantic_v1")
            .limit(1)
        )
        if pipeline is not None:
            return pipeline
        pipeline = PipelineDefinition(
            pipeline_key="analysis_object_semantic_v1",
            display_name="分析对象主观题语义分析 V1",
            definition_json={"nodes": ["subjective_llm_semantic"]},
        )
        session.add(pipeline)
        session.flush()
        session.add(
            PipelineNodeDefinition(
                pipeline_id=pipeline.id,
                node_key="subjective_llm_semantic",
                definition_json={"ordinal": 1},
            )
        )
        session.flush()
        return pipeline
```

- [ ] **Step 3: Add route**

Modify `src/nps_platform/api/routes_workbench.py`:

```python
from fastapi import APIRouter, HTTPException, Query
```

already imports `HTTPException`; add imports:

```python
from nps_platform.llm.providers import LlmProviderConfigurationError
from nps_platform.schemas.workbench import SemanticRunRequest, SemanticRunResponse
from nps_platform.services.semantic_runs import SemanticRunService, SemanticRunValidationError
```

Add factory:

```python
def semantic_run_service() -> SemanticRunService:
    return SemanticRunService(Settings())
```

Add route:

```python
@router.post(
    "/months/{period_key}/analysis-objects/{object_id}/semantic-runs",
    response_model=SemanticRunResponse,
)
def run_analysis_object_semantic(
    period_key: str,
    object_id: str,
    request: SemanticRunRequest,
) -> SemanticRunResponse:
    try:
        return semantic_run_service().run(
            period_key=period_key,
            object_id=object_id,
            request=request,
        )
    except (SemanticRunValidationError, LlmProviderConfigurationError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except ValueError as exc:
        raise not_found(exc) from exc
```

- [ ] **Step 4: Run API tests**

Run:

```bash
PYTHONPATH=src $HOME/.base-env/bin/pytest tests/test_workbench_api.py::test_analysis_object_semantic_run_api_creates_fake_task_and_harness_trace tests/test_workbench_api.py::test_analysis_object_semantic_run_api_dry_run_skips_raw_output -q
```

Expected: both tests pass.

- [ ] **Step 5: Commit backend semantic run API**

```bash
git add src/nps_platform/schemas/workbench.py src/nps_platform/llm/semantic_parser.py src/nps_platform/services/semantic_runs.py src/nps_platform/api/routes_workbench.py tests/test_workbench_api.py
git commit -m "feat: add semantic run api"
```

## Task 4: Frontend Semantic Run Action

**Files:**
- Modify: `frontend/src/types/workbench.ts`
- Modify: `frontend/src/api.ts`
- Modify: `frontend/src/components/AnalysisObjectDetailPanel.tsx`
- Modify: `frontend/src/components/BoardWorkbenchPage.tsx`
- Modify: `frontend/src/App.tsx`
- Modify: `frontend/src/styles.css`

- [ ] **Step 1: Add frontend types**

Add to `frontend/src/types/workbench.ts`:

```ts
export type SemanticRunRequest = {
  dry_run?: boolean;
  max_samples?: number;
  provider?: string | null;
  model_name?: string | null;
};

export type SemanticRunResponse = {
  task_id: string;
  run_id: string;
  raw_output_id?: string | null;
  period_key: string;
  analysis_object_id: string;
  semantic_question_id: string;
  semantic_question_name: string;
  status: string;
  dry_run: boolean;
  text_count: number;
  input_sample_count: number;
  parsed_item_count: number;
  provider: string;
  model_name: string;
  harness_trace_url: string;
  warnings: string[];
};
```

- [ ] **Step 2: Add API fetcher**

Modify `frontend/src/api.ts`:

```ts
export async function runAnalysisObjectSemantic(
  periodKey: string,
  objectId: string,
  payload: SemanticRunRequest = {},
) {
  const response = await fetch(
    `${API_BASE}/api/months/${encodeURIComponent(periodKey)}/analysis-objects/${encodeURIComponent(objectId)}/semantic-runs`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    },
  );
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || "Failed to run semantic analysis");
  }
  return response.json() as Promise<SemanticRunResponse>;
}
```

- [ ] **Step 3: Add detail panel props and button**

Modify `frontend/src/components/AnalysisObjectDetailPanel.tsx` props:

```ts
type AnalysisObjectDetailPanelProps = {
  detail: AnalysisObjectDetailResponse | null;
  loading: boolean;
  error: string | null;
  semanticRunning: boolean;
  semanticRunError: string | null;
  onOpenHarness: () => void;
  onRunSemantic: () => void;
};
```

In the LLM title action area, add:

```tsx
<div className="analysis-detail-actions">
  <button
    className="nps-secondary-button"
    type="button"
    disabled={semanticRunning || !detail.semantic_summary.unit}
    onClick={onRunSemantic}
  >
    {detail.semantic_summary.llm_task_id ? "重跑语义分析" : "运行语义分析"}
  </button>
</div>
```

Below the title, show:

```tsx
{semanticRunning ? <div className="analysis-status">正在运行语义分析...</div> : null}
{semanticRunError ? <div className="analysis-status analysis-status--error">{semanticRunError}</div> : null}
```

- [ ] **Step 4: Pass props through BoardWorkbenchPage**

Modify `frontend/src/components/BoardWorkbenchPage.tsx` props:

```ts
semanticRunning: boolean;
semanticRunError: string | null;
onRunSemantic: () => void;
```

Pass those props into `AnalysisObjectDetailPanel`.

- [ ] **Step 5: Wire App state and handler**

Modify `frontend/src/App.tsx`:

```ts
const [semanticRunning, setSemanticRunning] = useState(false);
const [semanticRunError, setSemanticRunError] = useState<string | null>(null);
```

Add handler:

```ts
function refreshAnalysisDetail(objectId: string) {
  if (!selectedMonth) return Promise.resolve(null);
  setAnalysisDetailLoading(true);
  setAnalysisDetailError(null);
  return fetchAnalysisObjectDetail(selectedMonth, objectId)
    .then((detail) => {
      setAnalysisDetail(detail);
      return detail;
    })
    .catch((requestError: unknown) => {
      setAnalysisDetailError(getErrorMessage(requestError, "分析对象详情加载失败"));
      return null;
    })
    .finally(() => setAnalysisDetailLoading(false));
}

function handleRunSemantic() {
  if (!selectedMonth || !selectedDetailObjectId) return;
  setSemanticRunning(true);
  setSemanticRunError(null);
  runAnalysisObjectSemantic(selectedMonth, selectedDetailObjectId, {
    provider: "fake",
    max_samples: 80,
  })
    .then((result) => {
      return refreshAnalysisDetail(selectedDetailObjectId).then(() => {
        if (result.task_id) {
          return fetchLlmHarnessTrace(result.task_id).then((trace) => {
            setHarnessTrace(trace);
            setHarnessDrawerOpen(true);
          });
        }
        return null;
      });
    })
    .catch((requestError: unknown) => {
      setSemanticRunError(getErrorMessage(requestError, "语义分析运行失败"));
    })
    .finally(() => setSemanticRunning(false));
}
```

For V1 frontend, use `provider: "fake"` to avoid accidental paid/slow calls from the UI. DeepSeek remains available through the API and can be enabled in a later provider selector.

- [ ] **Step 6: Add styles**

Add to `frontend/src/styles.css`:

```css
.analysis-detail-title .analysis-detail-actions {
  margin-left: auto;
}
```

- [ ] **Step 7: Run frontend build**

Run:

```bash
npm --prefix frontend run build
```

Expected: TypeScript and Vite build pass.

- [ ] **Step 8: Commit frontend semantic action**

```bash
git add frontend/src/types/workbench.ts frontend/src/api.ts frontend/src/components/AnalysisObjectDetailPanel.tsx frontend/src/components/BoardWorkbenchPage.tsx frontend/src/App.tsx frontend/src/styles.css
git commit -m "feat: add semantic run action"
```

## Task 5: End-To-End Verification

**Files:**
- No code changes unless verification exposes a bug.

- [ ] **Step 1: Run backend test suite subset**

Run:

```bash
PYTHONPATH=src $HOME/.base-env/bin/pytest tests/test_llm_harness.py tests/test_workbench_api.py tests/test_driver_suite.py tests/test_subjective_pipeline.py -q
```

Expected: all selected tests pass.

- [ ] **Step 2: Run frontend build**

Run:

```bash
npm --prefix frontend run build
```

Expected: build succeeds. Vite chunk size warning is acceptable.

- [ ] **Step 3: Restart backend server**

If port 8000 is already serving an older process, run:

```bash
kill $(lsof -tiTCP:8000 -sTCP:LISTEN)
$HOME/.base-env/bin/python - <<'PY'
import os
import subprocess

log = open('/tmp/nps-api.log', 'ab')
subprocess.Popen(
    [os.path.expanduser('~/.base-env/bin/python'), '-m', 'uvicorn', 'nps_platform.api.app:app', '--host', '127.0.0.1', '--port', '8000'],
    cwd='/Users/yr/ai/nps',
    env={**os.environ, 'PYTHONPATH': 'src'},
    stdout=log,
    stderr=log,
    start_new_session=True,
)
PY
```

Then verify:

```bash
curl -sS -o /tmp/nps-health.json -w "%{http_code}" http://127.0.0.1:8000/api/months
```

Expected: `200`.

- [ ] **Step 4: Browser verification**

Open `http://127.0.0.1:5175/` in the in-app browser.

Actions:

1. Click `板块分析`.
2. Click `产品体验评分`.
3. Click `续航补能评分`.
4. Confirm LLM section shows `续航补能不满意原因`.
5. Click `重跑语义分析`.
6. Confirm Harness drawer opens and shows a new `Task ID`, `raw_output`, and `parsed_output`.

- [ ] **Step 5: Final status**

Run:

```bash
git status --short
git log --oneline -5
```

Expected: clean working tree and recent semantic run commits visible.
