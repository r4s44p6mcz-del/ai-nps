from pathlib import Path

import pytest

from nps_platform.business.column_refs import column_index_to_letter, column_letter_to_index
from nps_platform.business.config import load_business_config
from nps_platform.business.validation import BusinessConfigValidationError, validate_business_config
from nps_platform.importers.excel_importer import inspect_workbook

CONFIG_PATH = Path("configs/nps_business/avatr_90day_v1.yaml")
EXCEL_PATH = Path("NPS—VOC -4月 - PNPS.xlsx")


def test_column_letter_conversion_supports_late_nps_columns():
    assert column_letter_to_index("A") == 0
    assert column_letter_to_index("BQ") == 68
    assert column_letter_to_index("BT") == 71
    assert column_index_to_letter(0) == "A"
    assert column_index_to_letter(68) == "BQ"
    assert column_index_to_letter(71) == "BT"


def test_canonical_business_config_validates_against_source_sheet():
    workbook = inspect_workbook(EXCEL_PATH)
    config = load_business_config(CONFIG_PATH)

    report = validate_business_config(config, workbook)

    assert report.source_sheet_name == "90天NPS源数据"
    assert report.response_count == 8601
    assert report.group_count >= 40
    assert report.field_count >= 50
    assert "overall" in report.group_codes
    assert "product_experience" in report.group_codes
    assert "endurance_recharge" in report.group_codes


def test_identity_column_is_not_allowed_as_group_field():
    workbook = inspect_workbook(EXCEL_PATH)
    config = load_business_config(CONFIG_PATH)
    config.groups[0].fields[0].source_column_letter = "A"
    config.groups[0].fields[0].source_column_name = "问卷下发ID"

    with pytest.raises(BusinessConfigValidationError, match="问卷下发ID"):
        validate_business_config(config, workbook)


def test_sensitive_and_high_cardinality_attributes_are_declared():
    config = load_business_config(CONFIG_PATH)

    collection = config.attributes["collection"]
    profile = config.attributes["profile"]

    assert collection["ip_address"].privacy_level == "sensitive"
    assert profile["customer_number"].privacy_level == "quasi_identifier"
    assert profile["customer_number"].high_cardinality is True
