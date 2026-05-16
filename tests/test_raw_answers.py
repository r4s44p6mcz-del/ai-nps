from uuid import uuid4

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


def test_raw_answer_unknown_question_filter_returns_empty_page():
    period_key = MonthService(Settings().database_url).list_months()[0].period_key
    service = RawAnswerService(Settings().database_url)

    result = service.list_answers(period_key=period_key, question_id=str(uuid4()), limit=25)

    assert result.period_key == period_key
    assert result.total == 0
    assert result.rows == []
