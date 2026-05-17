from nps_platform.config import Settings
from nps_platform.services.months import MonthService
from nps_platform.services.sql_copilot import SqlCopilotService, validate_readonly_sql


def _analysis_period() -> str:
    months = MonthService(Settings().database_url).list_months()
    assert months
    return months[0].period_key


def test_validate_readonly_sql_rejects_mutation():
    result = validate_readonly_sql("drop table core.response")

    assert result.allowed is False
    assert any("DROP" in reason for reason in result.reasons)


def test_validate_readonly_sql_adds_limit_for_select():
    result = validate_readonly_sql("select * from fact_answer_long")

    assert result.allowed is True
    assert result.normalized_sql.lower().endswith("limit 200")


def test_validate_readonly_sql_clamps_large_limit():
    result = validate_readonly_sql("select * from fact_answer_long limit 100000")

    assert result.allowed is True
    assert result.normalized_sql.lower().endswith("limit 5000")


def test_copilot_generates_structure_gap_query_with_month_filter():
    period_key = _analysis_period()
    service = SqlCopilotService(Settings().database_url)

    response = service.preview(
        period_key=period_key,
        object_key="quality_structure_gaps",
        user_prompt="找出当前月份问卷结构缺口",
        scenario_key="structure_gaps",
    )

    assert response.safety.allowed is True
    assert "quality_structure_gaps" in response.generated_sql
    assert period_key in response.generated_sql
    assert response.used_objects == ["quality_structure_gaps"]
