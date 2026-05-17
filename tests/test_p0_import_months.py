from pathlib import Path

import pytest

from nps_platform.constants import RESPONSE_MONTH_COLUMN
from nps_platform.importers.excel_importer import (
    ColumnProfile,
    SheetProfile,
    WorkbookProfile,
    inspect_workbook,
)
from nps_platform.initialization import (
    _attribute_values,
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


def test_alias_month_column_is_normalized_to_submission_month_attribute():
    sheet = SheetProfile(
        sheet_name="4月总体",
        row_count=1,
        column_count=2,
        sheet_sha256="test",
        columns=[
            ColumnProfile(
                column_index=0,
                column_name="月份",
                inferred_type="category",
                sample_values=["2026-04"],
            ),
            ColumnProfile(
                column_index=1,
                column_name="总体体验",
                inferred_type="number",
                sample_values=[9],
            ),
        ],
        rows=[{"月份": "2026-04", "总体体验": 9}],
    )
    workbook = WorkbookProfile(
        file_name="fixture.xlsx",
        file_path="fixture.xlsx",
        file_sha256="test",
        sheets=[sheet],
    )

    class Structure:
        nodes = [
            type("Node", (), {"source_column": "月份"})(),
            type("Node", (), {"source_column": "总体体验"})(),
        ]

    assert unique_months_from_sheet(workbook.sheets[0]) == ["2026-04"]

    attributes = _attribute_values(sheet.rows[0], Structure(), month_column="月份")

    assert attributes[RESPONSE_MONTH_COLUMN] == "2026-04"


def test_select_analysis_sheet_rejects_negative_sheet_index():
    workbook = WorkbookProfile(
        file_name="fixture.xlsx",
        file_path="fixture.xlsx",
        file_sha256="test",
        sheets=[
            SheetProfile(
                sheet_name="4月总体",
                row_count=0,
                column_count=0,
                sheet_sha256="test",
                columns=[],
                rows=[],
            )
        ],
    )

    with pytest.raises(ValueError, match="sheet_index must be non-negative"):
        select_analysis_sheet(workbook, sheet_name=None, sheet_index=-1)
