from nps_platform.config import Settings
from nps_platform.services.months import MonthService
from nps_platform.services.structure_gaps import StructureGapService


def _analysis_period() -> str:
    months = MonthService(Settings().database_url).list_months()
    assert months
    return months[0].period_key


def test_structure_gaps_expose_actionable_items():
    period_key = _analysis_period()
    service = StructureGapService(Settings().database_url)

    gaps = service.list_gaps(period_key)

    assert all(gap.period_key == period_key for gap in gaps)
    assert all(gap.summary for gap in gaps)
    assert all(gap.suggested_action for gap in gaps)
    assert {gap.severity for gap in gaps}.issubset({"high", "medium", "info"})


def test_related_objects_for_service_board_have_fallback_items():
    period_key = _analysis_period()
    service = StructureGapService(Settings().database_url)
    selected = service.find_object_by_display_name(period_key, "销售服务")

    result = service.related_objects(period_key, selected.object_id)

    assert result.selected_object_id == selected.object_id
    assert result.direct_children or result.related_objects
    assert any(
        item.business_domain == "销售服务"
        for item in [*result.direct_children, *result.related_objects]
    )
