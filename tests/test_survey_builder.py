from dataclasses import asdict
import json
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
REAL_WORKBOOK = PROJECT_ROOT / "NPS—VOC -4月 - PNPS.xlsx"

sys.path.insert(0, str(PROJECT_ROOT))

from nps_platform.importers.excel_importer import ColumnProfile, SheetProfile
from nps_platform.importers.excel_importer import inspect_workbook
from nps_platform.inference.path_templates import ENDURANCE_EDGE_CONDITIONS
from nps_platform.inference.survey_builder import build_survey_structure
from tests.fixtures.make_excel_fixture import make_excel_fixture


def test_builds_endurance_path_from_fixture(tmp_path):
    workbook = inspect_workbook(make_excel_fixture(tmp_path / "fixture.xlsx"))
    sheet = workbook.sheets[0]

    structure = build_survey_structure(sheet, period_key="2026-04")

    path_names = [node.display_name for node in structure.endurance_path]
    assert path_names == [
        "总体体验评分",
        "总体改进方向",
        "产品体验评分",
        "产品体验改进方向",
        "续航补能评分",
        "续航补能不满意原因",
    ]
    assert len(structure.edges) == 5
    assert {
        (edge.source_display_name, edge.target_display_name): edge.condition
        for edge in structure.edges
    } == ENDURANCE_EDGE_CONDITIONS
    assert structure.missing_path_names == []
    assert structure.duplicate_display_names == {}
    json.dumps(asdict(structure), ensure_ascii=False)


def test_builds_complete_endurance_path_from_real_april_sheet():
    workbook = inspect_workbook(REAL_WORKBOOK)
    sheet = next(sheet for sheet in workbook.sheets if sheet.sheet_name == "4月总体")

    structure = build_survey_structure(sheet, period_key="2026-04")

    assert [node.display_name for node in structure.endurance_path] == [
        "总体体验评分",
        "总体改进方向",
        "产品体验评分",
        "产品体验改进方向",
        "续航补能评分",
        "续航补能不满意原因",
    ]
    assert structure.missing_path_names == []
    assert len(structure.edges) == 5


def test_reports_missing_endurance_path_names():
    sheet = SheetProfile(
        sheet_name="缺节点测试",
        row_count=1,
        column_count=1,
        sheet_sha256="test",
        columns=[
            ColumnProfile(
                column_index=0,
                column_name="综合您的整体体验，您有多大可能推荐阿维塔？",
                inferred_type="number",
                sample_values=[8],
            )
        ],
        rows=[],
    )

    structure = build_survey_structure(sheet, period_key="2026-04")

    assert structure.missing_path_names == [
        "总体改进方向",
        "产品体验评分",
        "产品体验改进方向",
        "续航补能评分",
        "续航补能不满意原因",
    ]


def test_reports_duplicate_display_names():
    sheet = SheetProfile(
        sheet_name="重复名称测试",
        row_count=1,
        column_count=2,
        sheet_sha256="test",
        columns=[
            ColumnProfile(
                column_index=0,
                column_name="产品体验",
                inferred_type="number",
                sample_values=[7],
            ),
            ColumnProfile(
                column_index=1,
                column_name="产品体验",
                inferred_type="number",
                sample_values=[8],
            ),
        ],
        rows=[],
    )

    structure = build_survey_structure(sheet, period_key="2026-04")

    assert structure.duplicate_display_names == {"产品体验评分": ["产品体验", "产品体验"]}
