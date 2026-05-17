from pathlib import Path

from nps_platform.business.builder import build_business_model, build_business_response
from nps_platform.business.config import load_business_config
from nps_platform.business.validation import validate_business_config
from nps_platform.importers.excel_importer import inspect_workbook

CONFIG_PATH = Path("configs/nps_business/avatr_90day_v1.yaml")
EXCEL_PATH = Path("NPS—VOC -4月 - PNPS.xlsx")


def _model_and_sheet():
    workbook = inspect_workbook(EXCEL_PATH)
    config = load_business_config(CONFIG_PATH)
    validate_business_config(config, workbook)
    sheet = next(item for item in workbook.sheets if item.sheet_name == "90天NPS源数据")
    return build_business_model(config, sheet), sheet


def test_business_model_builds_confirmed_group_hierarchy():
    model, _sheet = _model_and_sheet()

    root = model.group_by_code["overall"]
    product = model.group_by_code["product_experience"]
    endurance = model.group_by_code["endurance_recharge"]

    assert root.name == "综合"
    assert root.parent_group_code is None
    assert product.parent_group_code == "overall"
    assert endurance.parent_group_code == "product_experience"
    product_attributes = [
        item.name
        for item in model.children_of("product_experience")
        if item.group_kind == "product_attribute"
    ]
    assert product_attributes == [
        "整体造型设计",
        "续航补能",
        "空间舒适体验",
        "驾驶体验",
        "内外饰品质",
        "智能空间",
        "辅助驾驶",
        "健康安全",
    ]
    assert {item.name for item in model.children_of("endurance_recharge")} >= {"续航", "能耗"}


def test_business_model_keeps_non_contiguous_brand_fields_together():
    model, _sheet = _model_and_sheet()

    brand_fields = [field.source_column_letter for field in model.fields_for_group("brand_image")]

    assert brand_fields == ["BQ", "W", "X", "Y"]


def test_business_response_parses_identity_attributes_answers_and_choices():
    model, sheet = _model_and_sheet()
    row = sheet.rows[0]

    response = build_business_response(model, row, source_row_no=2)

    assert response.survey_dispatch_id
    assert response.attributes["submitted_month"]
    assert "问卷下发ID" not in {field.source_column_name for field in model.fields}
    assert any(
        answer.field_code == "overall_nps" and answer.numeric_value is not None
        for answer in response.answers
    )
    assert any(
        answer.field_code == "overall_improvement_opportunities" and answer.choice_items
        for answer in response.answers
    )


def test_business_response_uses_exact_option_match_for_prefix_options():
    model, sheet = _model_and_sheet()
    field = model.field_by_code["sales_service_improvement_opportunities"]
    row = next(
        item
        for item in sheet.rows
        if item.get(field.source_column_name)
        and "门店位置便利性及设施、环境"
        in str(item[field.source_column_name])
    )

    response = build_business_response(model, row, source_row_no=2)
    answer = next(
        item
        for item in response.answers
        if item.field_code == "sales_service_improvement_opportunities"
    )
    choice = next(
        item
        for item in answer.choice_items
        if item.normalized_option_value == "门店位置便利性及设施、环境"
    )

    assert (
        choice.option_code
        == "sales_service_improvement_opportunities:门店位置便利性及设施_环境"
    )


def test_business_response_marks_pre_version_brand_fields_not_in_version():
    model, sheet = _model_and_sheet()
    row = next(item for item in sheet.rows if item.get("提交月份") == "2025-09")

    response = build_business_response(model, row, source_row_no=2)

    assert response.group_states["brand_image"].reach_state == "not_reached"
    brand_field_states = {
        field.field_code: response.field_states[field.field_code].state
        for field in model.fields_for_group("brand_image")
    }
    assert set(brand_field_states.values()) == {"not_in_version"}


def test_business_response_marks_product_quality_and_after_sales_states():
    model, sheet = _model_and_sheet()
    quality_row = next(
        row for row in sheet.rows if row.get("您因【产品质量】而犹豫推荐，是因为以下哪个因素？")
    )
    after_sales_no_row = next(
        row for row in sheet.rows if row.get("请问您是否有进店做过维保服务？") == "否"
    )

    quality_response = build_business_response(model, quality_row, source_row_no=2)
    after_sales_response = build_business_response(model, after_sales_no_row, source_row_no=2)

    assert quality_response.group_states["product_quality"].reach_state == "reached"
    assert (
        quality_response.group_states["actual_quality_issue"].reach_state == "reached"
        or quality_response.group_states["quality_concern"].reach_state == "reached"
    )
    assert after_sales_response.group_states["maintenance_service"].reach_state == "not_reached"
    assert after_sales_response.group_states["after_sales_support"].reach_state == "reached"
