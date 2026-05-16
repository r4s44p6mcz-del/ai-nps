from pathlib import Path

from nps_platform.constants import RESPONSE_MONTH_COLUMN
from nps_platform.importers.excel_importer import inspect_workbook
from nps_platform.initialization import (
    build_initialization_preview,
    select_analysis_sheet,
    unique_months_from_sheet,
)


def test_first_sheet_is_default_analysis_sheet_for_npx_workbook():
    workbook = inspect_workbook(Path("npx.xlsx"))

    sheet = select_analysis_sheet(workbook, sheet_name=None, sheet_index=0)

    assert sheet.sheet_name == workbook.sheets[0].sheet_name
    assert RESPONSE_MONTH_COLUMN in [column.column_name for column in sheet.columns]


def test_unique_months_are_read_from_submission_month_column():
    workbook = inspect_workbook(Path("npx.xlsx"))
    sheet = select_analysis_sheet(workbook, sheet_name=None, sheet_index=0)

    months = unique_months_from_sheet(sheet)

    assert len(months) >= 1
    assert all(isinstance(month, str) and month for month in months)
    assert "90d" not in months


def test_initialization_preview_uses_months_instead_of_fixed_period_key():
    workbook = inspect_workbook(Path("npx.xlsx"))

    preview = build_initialization_preview(
        workbook,
        sheet_name=None,
        sheet_index=0,
        period_key=None,
    )

    assert preview["analysis"]["period_key"] == "multi_month"
    assert preview["analysis"]["month_column"] == RESPONSE_MONTH_COLUMN
    assert preview["analysis"]["detected_month_count"] >= 1
