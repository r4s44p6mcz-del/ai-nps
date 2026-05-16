from uuid import uuid4

from sqlalchemy import delete, select

from nps_platform.config import Settings
from nps_platform.db import make_session_factory
from nps_platform.models.core import QuestionNode, SurveyVersion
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


def test_raw_answer_unknown_question_filter_returns_empty_page():
    period_key = MonthService(Settings().database_url).list_months()[0].period_key
    service = RawAnswerService(Settings().database_url)

    result = service.list_answers(period_key=period_key, question_id=str(uuid4()), limit=25)

    assert result.period_key == period_key
    assert result.total == 0
    assert result.rows == []


def test_raw_answer_out_of_period_question_filter_returns_empty_page():
    settings = Settings()
    period_key = MonthService(settings.database_url).list_months()[0].period_key
    contaminating_version_id, contaminating_question_id = _insert_contaminating_question(
        settings.database_url
    )
    service = RawAnswerService(settings.database_url)

    try:
        result = service.list_answers(
            period_key=period_key,
            question_id=contaminating_question_id,
            limit=25,
        )

        assert result.period_key == period_key
        assert result.total == 0
        assert result.rows == []
    finally:
        _delete_contaminating_question(
            settings.database_url,
            contaminating_question_id,
            contaminating_version_id,
        )


def _insert_contaminating_question(database_url: str) -> tuple[str, str]:
    session_factory = make_session_factory(database_url)
    with session_factory() as session:
        import_sheet_id = session.scalar(select(SurveyVersion.import_sheet_id).limit(1))
        assert import_sheet_id is not None
        version = SurveyVersion(
            import_sheet_id=import_sheet_id,
            version_key=f"test-raw-contaminant-{uuid4()}",
            period_key="test-contaminant",
        )
        session.add(version)
        session.flush()
        question = QuestionNode(
            survey_version_id=version.id,
            source_column=f"test-raw-contaminant-{uuid4()}",
            display_name="测试原始答案跨期污染题目",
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
