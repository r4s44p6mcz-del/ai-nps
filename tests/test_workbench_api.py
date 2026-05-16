from fastapi.testclient import TestClient
from sqlalchemy import select

from nps_platform.api.app import create_app
from nps_platform.config import Settings
from nps_platform.db import make_session_factory
from nps_platform.models.ai import LlmTask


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
        task_id = session.scalar(select(LlmTask.id).order_by(LlmTask.id).limit(1))
        assert task_id is not None
        return task_id
