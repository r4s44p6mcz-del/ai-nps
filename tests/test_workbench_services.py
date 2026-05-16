from nps_platform.schemas.workbench import (
    AnalysisTool,
    AnswerBundleResponse,
    ModuleSummary,
    QuestionSummary,
    ScopeSummary,
)
from nps_platform.config import Settings
from nps_platform.services.workbench import WorkbenchService


def _active_scope(service: WorkbenchService):
    scopes = service.list_scopes()
    assert scopes
    return scopes[0]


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


def test_workbench_service_lists_initialized_scope_and_modules():
    service = WorkbenchService(Settings().database_url)

    scope = _active_scope(service)
    modules = service.list_modules(scope.scope_id)

    assert scope.response_count > 0
    assert scope.question_count > 0
    assert any(module.module_key == "产品体验" for module in modules)
    assert sum(module.question_count for module in modules) == scope.question_count


def test_workbench_service_groups_scopes_by_submission_month():
    service = WorkbenchService(Settings().database_url)

    scopes = service.list_scopes()
    response_counts = {scope.period_key: scope.response_count for scope in scopes}

    assert response_counts["2026-04"] == 324
    assert response_counts["2026-05"] == 43
    assert "90d" not in response_counts


def test_workbench_service_lists_questions_by_module():
    service = WorkbenchService(Settings().database_url)
    scope = _active_scope(service)

    questions = service.list_questions(scope.scope_id, module_key="产品体验")

    assert len(questions) > 1
    assert any(question.display_name == "产品体验评分" for question in questions)
    assert any(question.display_name == "续航补能评分" for question in questions)
    assert all(question.module == "产品体验" for question in questions)


def test_workbench_service_builds_survey_tree_with_branch_edges():
    service = WorkbenchService(Settings().database_url)
    scope = _active_scope(service)

    tree = service.get_survey_tree(scope.scope_id)

    assert tree.scope.scope_id == scope.scope_id
    assert len(tree.nodes) == scope.question_count
    assert len(tree.edges) == 5
    assert [edge.label for edge in tree.edges] == [
        "0-8",
        "选择 产品体验",
        "0-8",
        "选择 续航补能",
        "0-8",
    ]


def test_workbench_service_builds_answer_bundle_for_any_question_node():
    service = WorkbenchService(Settings().database_url)
    scope = _active_scope(service)
    question = next(
        item for item in service.list_questions(scope.scope_id, module_key="产品体验")
        if item.display_name == "产品体验评分"
    )

    bundle = service.get_answer_bundle(scope.scope_id, question.question_id)

    assert bundle.question.question_id == question.question_id
    assert bundle.score_summary["n"] == scope.response_count
    assert bundle.score_summary["mean"] is not None
    assert bundle.node_state["answered"] == scope.response_count
    assert any(edge.label == "选择 产品体验" for edge in bundle.upstream_path)
    assert any(item.display_name == "产品体验改进方向" for item in bundle.downstream_questions)
    assert any(tool.tool_key == "metric" and tool.available for tool in bundle.available_tools)
