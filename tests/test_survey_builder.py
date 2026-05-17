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
    branch_edges = [edge for edge in structure.edges if edge.edge_type == "branch_condition"]
    assert len(branch_edges) == 5
    assert {
        (edge.source_display_name, edge.target_display_name): edge.condition
        for edge in branch_edges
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
    assert len([edge for edge in structure.edges if edge.edge_type == "branch_condition"]) == 5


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


def test_builds_service_domain_parent_links_without_endurance_template():
    sheet = SheetProfile(
        sheet_name="多业务域",
        row_count=3,
        column_count=5,
        sheet_sha256="service-domains",
        columns=[
            ColumnProfile(0, "综合您的整体体验，您有多大可能推荐阿维塔？", "number", [9, 8, 6]),
            ColumnProfile(1, "销售服务", "number", [10, 8, 6]),
            ColumnProfile(2, "购车环节中，您还有哪些感受或建议？", "string", ["讲解清楚"]),
            ColumnProfile(3, "售后服务", "number", [9, 7, 5]),
            ColumnProfile(4, "维保服务中，您还有哪些不满意或建议？", "string", ["等待时间长"]),
        ],
        rows=[],
    )

    structure = build_survey_structure(sheet, period_key="2026-04")
    by_name = {node.display_name: node for node in structure.nodes}

    assert by_name["购车环节主观反馈"].parent_display_name == "销售服务"
    assert by_name["维保服务主观反馈"].parent_display_name == "售后服务"
    assert ("销售服务", "购车环节主观反馈") in {
        (edge.source_display_name, edge.target_display_name) for edge in structure.edges
    }
    assert ("售后服务", "维保服务主观反馈") in {
        (edge.source_display_name, edge.target_display_name) for edge in structure.edges
    }


def test_builds_product_sub_domain_links_for_multiple_domains():
    sheet = SheetProfile(
        sheet_name="产品域",
        row_count=3,
        column_count=5,
        sheet_sha256="product-domains",
        columns=[
            ColumnProfile(0, "产品体验", "number", [9, 8, 6]),
            ColumnProfile(1, "辅助驾驶是否满意", "number", [10, 8, 6]),
            ColumnProfile(2, "您对辅助驾驶还有哪些建议？", "string", ["识别变道不稳"]),
            ColumnProfile(3, "空间舒适是否满意", "number", [9, 8, 5]),
            ColumnProfile(4, "您对空间舒适还有哪些建议？", "string", ["后排坐垫偏短"]),
        ],
        rows=[],
    )

    structure = build_survey_structure(sheet, period_key="2026-04")
    edge_pairs = {(edge.source_display_name, edge.target_display_name) for edge in structure.edges}

    assert ("产品体验评分", "辅助驾驶评分") in edge_pairs
    assert ("辅助驾驶评分", "辅助驾驶主观反馈") in edge_pairs
    assert ("产品体验评分", "空间舒适评分") in edge_pairs
    assert ("空间舒适评分", "空间舒适主观反馈") in edge_pairs
