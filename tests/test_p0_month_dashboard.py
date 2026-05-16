from uuid import uuid4

from sqlalchemy import delete, func, select

from nps_platform.config import Settings
from nps_platform.constants import RESPONSE_MONTH_COLUMN
from nps_platform.db import make_session_factory
from nps_platform.models.core import QuestionNode, Response, SurveyVersion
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


def test_month_question_count_is_scoped_to_period_survey_versions():
    settings = Settings()
    service = MonthService(settings.database_url)
    period_key = service.list_months()[0].period_key
    contaminating_version_id, contaminating_question_id = _insert_contaminating_question(settings.database_url)

    try:
        expected = _allowed_question_count(settings.database_url, period_key)

        month = next(item for item in service.list_months() if item.period_key == period_key)

        assert month.question_count == expected
    finally:
        _delete_contaminating_question(settings.database_url, contaminating_question_id, contaminating_version_id)


def test_analysis_objects_are_level_aware_and_comparable():
    month_service = MonthService(Settings().database_url)
    period_key = month_service.list_months()[0].period_key
    object_service = AnalysisObjectService(Settings().database_url)

    objects = object_service.list_objects(period_key)

    assert any(item.analysis_level == "overall" for item in objects)
    assert any(item.analysis_level == "board" for item in objects)
    assert all(item.comparable_group for item in objects)


def test_analysis_objects_are_scoped_to_period_survey_versions():
    settings = Settings()
    month_service = MonthService(settings.database_url)
    period_key = month_service.list_months()[0].period_key
    object_service = AnalysisObjectService(settings.database_url)
    contaminating_version_id, contaminating_question_id = _insert_contaminating_question(settings.database_url)

    try:
        allowed_question_ids = _allowed_question_ids(settings.database_url, period_key)

        objects = object_service.list_objects(period_key)

        assert objects
        assert {item.question_id for item in objects}.issubset(allowed_question_ids)
    finally:
        _delete_contaminating_question(settings.database_url, contaminating_question_id, contaminating_version_id)


def _allowed_survey_version_ids(database_url: str, period_key: str) -> list[str]:
    session_factory = make_session_factory(database_url)
    with session_factory() as session:
        month_expr = Response.attributes_json.op("->>")(RESPONSE_MONTH_COLUMN)
        return list(
            session.scalars(
                select(Response.survey_version_id)
                .where(month_expr == period_key)
                .distinct()
            )
        )


def _allowed_question_ids(database_url: str, period_key: str) -> set[str]:
    survey_version_ids = _allowed_survey_version_ids(database_url, period_key)
    session_factory = make_session_factory(database_url)
    with session_factory() as session:
        return set(
            session.scalars(
                select(QuestionNode.id).where(QuestionNode.survey_version_id.in_(survey_version_ids))
            )
        )


def _allowed_question_count(database_url: str, period_key: str) -> int:
    survey_version_ids = _allowed_survey_version_ids(database_url, period_key)
    session_factory = make_session_factory(database_url)
    with session_factory() as session:
        return session.scalar(
            select(func.count(QuestionNode.id)).where(QuestionNode.survey_version_id.in_(survey_version_ids))
        ) or 0


def _insert_contaminating_question(database_url: str) -> tuple[str, str]:
    session_factory = make_session_factory(database_url)
    with session_factory() as session:
        import_sheet_id = session.scalar(select(SurveyVersion.import_sheet_id).limit(1))
        assert import_sheet_id is not None
        version = SurveyVersion(
            import_sheet_id=import_sheet_id,
            version_key=f"test-contaminant-{uuid4()}",
            period_key="test-contaminant",
        )
        session.add(version)
        session.flush()
        question = QuestionNode(
            survey_version_id=version.id,
            source_column=f"test-contaminant-{uuid4()}",
            display_name="测试污染问题",
            module="测试",
            question_type="single",
            ordinal=999999,
            analysis_level="question",
        )
        session.add(question)
        session.flush()
        version_id = version.id
        question_id = question.id
        session.commit()
        return version_id, question_id


def _delete_contaminating_question(database_url: str, question_id: str, version_id: str) -> None:
    session_factory = make_session_factory(database_url)
    with session_factory() as session:
        session.execute(delete(QuestionNode).where(QuestionNode.id == question_id))
        session.execute(delete(SurveyVersion).where(SurveyVersion.id == version_id))
        session.commit()
