from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import select

from nps_platform.api.app import create_app
from nps_platform.config import Settings
from nps_platform.db import make_session_factory
from nps_platform.models.ai import LlmRawOutput, LlmTask, SemanticExtraction


def _active_scope(client: TestClient) -> dict:
    scopes = client.get("/api/scopes").json()
    assert scopes
    return scopes[0]


def test_workbench_scope_and_modules_api():
    client = TestClient(create_app())

    scopes_response = client.get("/api/scopes")
    assert scopes_response.status_code == 200
    scopes = scopes_response.json()
    assert scopes
    scope = scopes[0]

    modules_response = client.get(f"/api/scopes/{scope['scope_id']}/modules")
    assert modules_response.status_code == 200
    modules = modules_response.json()
    assert any(module["module_key"] == "产品体验" for module in modules)


def test_workbench_question_bundle_api():
    client = TestClient(create_app())
    scope = _active_scope(client)
    questions = client.get(
        f"/api/scopes/{scope['scope_id']}/modules/产品体验/questions"
    ).json()
    question = next(item for item in questions if item["display_name"] == "产品体验评分")

    response = client.get(
        f"/api/scopes/{scope['scope_id']}/questions/{question['question_id']}/bundle"
    )

    assert response.status_code == 200
    body = response.json()
    assert body["question"]["display_name"] == "产品体验评分"
    assert body["score_summary"]["n"] == scope["response_count"]
    assert any(tool["tool_key"] == "metric" for tool in body["available_tools"])


def test_workbench_evidence_api_returns_generic_evidence_set():
    client = TestClient(create_app())
    scope = _active_scope(client)

    response = client.get(f"/api/scopes/{scope['scope_id']}/evidence")

    assert response.status_code == 200
    body = response.json()
    assert body["scope"]["scope_id"] == scope["scope_id"]
    assert isinstance(body["evidence"], list)
    assert isinstance(body["issue_candidates"], list)


def test_workbench_month_dashboard_and_analysis_object_apis():
    client = TestClient(create_app())

    months_response = client.get("/api/months")
    assert months_response.status_code == 200
    months = months_response.json()
    assert months
    period_key = months[0]["period_key"]

    dashboard_response = client.get(f"/api/months/{period_key}/dashboard")
    assert dashboard_response.status_code == 200
    dashboard = dashboard_response.json()
    assert dashboard["period_key"] == period_key
    assert dashboard["overall"]["metric"]["n"] > 0
    assert dashboard["board_metrics"]

    objects_response = client.get(f"/api/months/{period_key}/analysis-objects")
    assert objects_response.status_code == 200
    objects = objects_response.json()
    assert any(item["analysis_level"] == "overall" for item in objects)
    assert any(item["analysis_level"] == "board" for item in objects)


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
    assert body["semantic_summary"]["unit"]["question_name"] == "续航补能不满意原因"
    assert body["semantic_summary"]["text_count"] > 0
    assert "evidence" in body["evidence_set"]
    assert "transparent_fields" in body["harness"]


def test_structure_gap_api_returns_actionable_items():
    client = TestClient(create_app())
    period_key = client.get("/api/months").json()[0]["period_key"]

    response = client.get(f"/api/months/{period_key}/structure-gaps")

    assert response.status_code == 200
    rows = response.json()
    assert isinstance(rows, list)
    assert all("gap_type" in row and "suggested_action" in row for row in rows)


def test_related_objects_api_prevents_service_board_dead_end():
    client = TestClient(create_app())
    period_key = client.get("/api/months").json()[0]["period_key"]
    objects = client.get(f"/api/months/{period_key}/analysis-objects").json()
    sales = next(item for item in objects if item["display_name"] == "销售服务")

    response = client.get(
        f"/api/months/{period_key}/analysis-objects/{sales['object_id']}/related"
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["direct_children"] or payload["related_objects"]


def test_data_object_catalog_and_rows_api():
    client = TestClient(create_app())
    period_key = client.get("/api/months").json()[0]["period_key"]

    catalog = client.get(f"/api/months/{period_key}/data-objects")
    assert catalog.status_code == 200
    keys = {item["key"] for item in catalog.json()}
    assert "quality_structure_gaps" in keys

    detail = client.get(f"/api/months/{period_key}/data-objects/catalog_question_nodes")
    assert detail.status_code == 200
    assert detail.json()["fields"]

    rows = client.get(f"/api/months/{period_key}/data-objects/catalog_question_nodes/rows?limit=5")
    assert rows.status_code == 200
    assert rows.json()["rows"]


def test_sql_copilot_preview_api_returns_safe_sql():
    client = TestClient(create_app())
    period_key = client.get("/api/months").json()[0]["period_key"]

    response = client.post(
        f"/api/months/{period_key}/sql-copilot/preview",
        json={
            "object_key": "quality_structure_gaps",
            "scenario_key": "structure_gaps",
            "user_prompt": "找出当前月份问卷结构缺口",
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["safety"]["allowed"] is True
    assert period_key in payload["generated_sql"]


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

    detail_response = client.get(
        f"/api/months/{period_key}/analysis-objects/{detail_object['object_id']}/detail"
    )
    assert detail_response.status_code == 200
    detail = detail_response.json()
    assert detail["semantic_summary"]["llm_task_id"] == body["task_id"]
    assert detail["semantic_summary"]["parsed_item_count"] == 5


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


def test_workbench_month_survey_context_and_raw_answer_apis():
    client = TestClient(create_app())
    period_key = client.get("/api/months").json()[0]["period_key"]

    context_response = client.get(f"/api/months/{period_key}/survey-context")
    assert context_response.status_code == 200
    context = context_response.json()
    assert context["period_key"] == period_key
    assert context["original_sections"]
    assert context["graph"]["nodes"]

    raw_answers_response = client.get(f"/api/months/{period_key}/raw-answers?limit=5")
    assert raw_answers_response.status_code == 200
    raw_answers = raw_answers_response.json()
    assert raw_answers["period_key"] == period_key
    assert raw_answers["rows"]


def test_workbench_harness_trace_api_returns_llm_task_detail():
    client = TestClient(create_app())
    task_id = _llm_task_id()

    response = client.get(f"/api/harness/llm-tasks/{task_id}")

    assert response.status_code == 200
    body = response.json()
    assert body["task_id"] == task_id
    assert body["prompt_template"]
    assert body["input_scope"]["max_concurrency"] >= 1
    assert body["raw_output_id"]
    assert body["raw_output_count"] >= 1
    assert body["raw_input"]
    assert body["raw_output"]
    assert body["parsed_output"]["item_count"] >= 0
    assert "parsed_output" in body["transparent_fields"]


def test_workbench_harness_trace_selects_latest_raw_output_with_matching_parse():
    settings = Settings()
    task_id = _llm_task_id()
    older_raw_id, newer_raw_id = _insert_harness_raw_outputs(settings.database_url, task_id)
    client = TestClient(create_app())

    try:
        response = client.get(f"/api/harness/llm-tasks/{task_id}")

        assert response.status_code == 200
        body = response.json()
        assert body["raw_output_id"] == newer_raw_id
        assert body["raw_output_count"] >= 2
        assert body["raw_output_selection_policy"] == "latest_created_at"
        assert body["raw_output"] == {"items": [{"theme": "newer raw"}]}
        assert body["parsed_output"]["items"][0]["theme"] == "newer parsed"
    finally:
        _delete_harness_raw_outputs(settings.database_url, [older_raw_id, newer_raw_id])


def test_workbench_harness_trace_api_returns_404_for_unknown_task():
    client = TestClient(create_app())

    response = client.get("/api/harness/llm-tasks/00000000-0000-0000-0000-000000000000")

    assert response.status_code == 404


def test_workbench_scope_endpoints_return_404_for_unknown_scope():
    client = TestClient(create_app())

    response = client.get("/api/scopes/unknown/modules")

    assert response.status_code == 404


def _llm_task_id() -> str:
    session_factory = make_session_factory(Settings().database_url)
    with session_factory() as session:
        task_id = session.scalar(
            select(LlmTask.id)
            .join(LlmRawOutput, LlmRawOutput.llm_task_id == LlmTask.id)
            .order_by(LlmTask.id)
            .limit(1)
        )
        assert task_id is not None
        return task_id


def _insert_harness_raw_outputs(database_url: str, task_id: str) -> tuple[str, str]:
    session_factory = make_session_factory(database_url)
    with session_factory() as session:
        older = LlmRawOutput(
            llm_task_id=task_id,
            raw_input_json={"attempt": "older"},
            raw_output_json={"items": [{"theme": "older raw"}]},
            latency_ms=1,
            created_at=datetime.now(UTC).replace(tzinfo=None) - timedelta(minutes=1),
        )
        newer = LlmRawOutput(
            llm_task_id=task_id,
            raw_input_json={"attempt": "newer"},
            raw_output_json={"items": [{"theme": "newer raw"}]},
            latency_ms=1,
            created_at=datetime.now(UTC).replace(tzinfo=None),
        )
        session.add_all([older, newer])
        session.flush()
        session.add_all(
            [
                SemanticExtraction(
                    llm_raw_output_id=older.id,
                    answer_text_id=None,
                    extraction_json={"theme": "older parsed"},
                    confidence=0.41,
                ),
                SemanticExtraction(
                    llm_raw_output_id=newer.id,
                    answer_text_id=None,
                    extraction_json={"theme": "newer parsed"},
                    confidence=0.91,
                ),
            ]
        )
        older_id = older.id
        newer_id = newer.id
        session.commit()
        return older_id, newer_id


def _delete_harness_raw_outputs(database_url: str, raw_output_ids: list[str]) -> None:
    session_factory = make_session_factory(database_url)
    with session_factory() as session:
        session.execute(
            SemanticExtraction.__table__.delete().where(
                SemanticExtraction.llm_raw_output_id.in_(raw_output_ids)
            )
        )
        session.execute(
            LlmRawOutput.__table__.delete().where(LlmRawOutput.id.in_(raw_output_ids))
        )
        session.commit()
