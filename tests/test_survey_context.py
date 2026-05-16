from nps_platform.config import Settings
from nps_platform.services.months import MonthService
from nps_platform.services.survey_context import SurveyContextService


def test_survey_context_has_original_view_and_path_graph():
    period_key = MonthService(Settings().database_url).list_months()[0].period_key
    service = SurveyContextService(Settings().database_url)

    context = service.get_context(period_key)

    assert context.period_key == period_key
    assert context.original_sections
    assert context.graph.nodes
    assert context.graph.edges
    assert isinstance(context.change_history, list)
