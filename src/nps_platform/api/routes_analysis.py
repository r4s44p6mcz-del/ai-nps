from __future__ import annotations

from fastapi import APIRouter

from nps_platform.analysis.pipeline import run_endurance_vertical_slice
from nps_platform.api.db_readers import endurance_analysis_from_db
from nps_platform.config import Settings
from nps_platform.importers.excel_importer import inspect_workbook
from nps_platform.initialization import DEFAULT_ANALYSIS_SHEET, DEFAULT_PERIOD_KEY, select_sheet
from nps_platform.schemas.api import AnalysisDemoResponse

router = APIRouter(prefix="/analysis", tags=["analysis"])


@router.get("/demo/endurance", response_model=AnalysisDemoResponse)
def endurance_demo() -> dict:
    settings = Settings()
    try:
        db_response = endurance_analysis_from_db(settings.database_url)
        if db_response is not None:
            return db_response
    except Exception:
        pass

    try:
        workbook = inspect_workbook(settings.nps_excel_path)
        sheet = select_sheet(workbook, DEFAULT_ANALYSIS_SHEET)
        return run_endurance_vertical_slice(sheet.rows, period_key=DEFAULT_PERIOD_KEY)
    except Exception:
        return _fallback_endurance_demo()


def _fallback_endurance_demo() -> dict:
    records = [
        {
            "车辆型号": "阿维塔12",
            "综合您的整体体验，您有多大可能推荐阿维塔？": 7,
            "产品体验": 6,
            "您选择【产品体验】的原因": "续航补能",
            "您对“续航补能”是否满意？": 5,
            "您认为“续航补能”哪些方面让您不满意？": "高速续航打折，充电速度不稳定",
        },
        {
            "车辆型号": "阿维塔07",
            "综合您的整体体验，您有多大可能推荐阿维塔？": 10,
            "产品体验": 9,
            "您选择【产品体验】的原因": "",
            "您对“续航补能”是否满意？": 9,
            "您认为“续航补能”哪些方面让您不满意？": "",
        },
    ]
    return run_endurance_vertical_slice(records, period_key="2026-04")
