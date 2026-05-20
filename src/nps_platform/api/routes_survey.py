from __future__ import annotations

from fastapi import APIRouter

from nps_platform.api.db_readers import branch_condition_label, survey_path_from_db
from nps_platform.config import Settings
from nps_platform.importers.excel_importer import inspect_workbook
from nps_platform.inference.survey_builder import build_survey_structure
from nps_platform.initialization import DEFAULT_ANALYSIS_SHEET, DEFAULT_PERIOD_KEY, select_sheet
from nps_platform.schemas.api import SurveyPathResponse

router = APIRouter(prefix="/survey", tags=["survey"])


@router.get("/demo/path", response_model=SurveyPathResponse)
def demo_survey_path() -> SurveyPathResponse:
    settings = Settings()
    try:
        db_response = survey_path_from_db(settings.database_url)
        if db_response is not None:
            return db_response
    except Exception:
        pass

    try:
        workbook = inspect_workbook(settings.nps_excel_path)
        sheet = select_sheet(workbook, DEFAULT_ANALYSIS_SHEET)
        structure = build_survey_structure(sheet, DEFAULT_PERIOD_KEY)
        node_ids = {
            node.display_name: f"q{index}"
            for index, node in enumerate(structure.endurance_path, start=1)
        }
        return SurveyPathResponse(
            nodes=[
                {"id": node_ids[node.display_name], "label": node.display_name}
                for node in structure.endurance_path
            ],
            edges=[
                {
                    "source": node_ids[edge.source_display_name],
                    "target": node_ids[edge.target_display_name],
                    "label": branch_condition_label(edge.condition),
                }
                for edge in structure.edges
                if edge.source_display_name in node_ids and edge.target_display_name in node_ids
                and edge.edge_type == "branch_condition"
            ],
        )
    except Exception:
        return _fallback_survey_path()


def _fallback_survey_path() -> SurveyPathResponse:
    return SurveyPathResponse(
        nodes=[
            {"id": "overall_score", "label": "总体体验评分"},
            {"id": "overall_improve", "label": "总体改进方向"},
            {"id": "product_score", "label": "产品体验评分"},
            {"id": "product_improve", "label": "产品体验改进方向"},
            {"id": "endurance_score", "label": "续航补能评分"},
            {"id": "endurance_reason", "label": "续航补能不满意原因"},
        ],
        edges=[
            {"source": "overall_score", "target": "overall_improve", "label": "0-8"},
            {"source": "overall_improve", "target": "product_score", "label": "选择 产品体验"},
            {"source": "product_score", "target": "product_improve", "label": "0-8"},
            {"source": "product_improve", "target": "endurance_score", "label": "选择 续航补能"},
            {"source": "endurance_score", "target": "endurance_reason", "label": "0-8"},
        ],
    )
