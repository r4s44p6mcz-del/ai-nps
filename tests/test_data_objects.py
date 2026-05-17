from nps_platform.config import Settings
from nps_platform.services.data_objects import DataObjectService
from nps_platform.services.months import MonthService


def _analysis_period() -> str:
    months = MonthService(Settings().database_url).list_months()
    assert months
    return months[0].period_key


def test_data_object_catalog_has_required_p0_objects():
    service = DataObjectService(Settings().database_url)

    objects = service.list_objects(_analysis_period())
    keys = {item.key for item in objects}

    assert {
        "fact_answer_long",
        "catalog_question_nodes",
        "catalog_question_edges",
        "quality_structure_gaps",
        "llm_task_trace",
    }.issubset(keys)


def test_question_node_object_explains_fields_and_returns_rows():
    service = DataObjectService(Settings().database_url)
    period_key = _analysis_period()

    detail = service.get_object(period_key, "catalog_question_nodes")
    page = service.list_rows(period_key, "catalog_question_nodes", limit=10, offset=0)

    assert detail.mission
    assert any(field.name == "display_name" for field in detail.fields)
    assert page.period_key == period_key
    assert page.object_key == "catalog_question_nodes"
    assert page.rows


def test_quality_structure_gaps_rows_use_gap_schema():
    service = DataObjectService(Settings().database_url)

    page = service.list_rows(_analysis_period(), "quality_structure_gaps", limit=20, offset=0)

    assert all("gap_type" in row for row in page.rows)
    assert all("suggested_action" in row for row in page.rows)


def test_fact_answer_long_total_counts_expanded_rows_not_samples_or_page_rows():
    service = DataObjectService(Settings().database_url)
    period_key = _analysis_period()

    sample_page = service.raw_answers.list_answers(period_key, limit=1, offset=0)
    fact_page = service.list_rows(period_key, "fact_answer_long", limit=10, offset=0)

    assert fact_page.total > sample_page.total
    assert fact_page.total >= len(fact_page.rows)
