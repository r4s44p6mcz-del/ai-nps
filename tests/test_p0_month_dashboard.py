from nps_platform.config import Settings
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


def test_analysis_objects_are_level_aware_and_comparable():
    month_service = MonthService(Settings().database_url)
    period_key = month_service.list_months()[0].period_key
    object_service = AnalysisObjectService(Settings().database_url)

    objects = object_service.list_objects(period_key)

    assert any(item.analysis_level == "overall" for item in objects)
    assert any(item.analysis_level == "board" for item in objects)
    assert all(item.comparable_group for item in objects)
