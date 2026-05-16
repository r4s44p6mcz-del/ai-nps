from dataclasses import asdict
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nps_platform.importers.excel_importer import inspect_workbook
from tests.fixtures.make_excel_fixture import make_complex_excel_fixture, make_excel_fixture


def test_inspect_workbook_reads_sheet_metadata(tmp_path):
    workbook = make_excel_fixture(tmp_path / "fixture.xlsx")
    result = inspect_workbook(Path(workbook))
    assert result.file_name == "fixture.xlsx"
    assert len(result.sheets) == 1
    sheet = result.sheets[0]
    assert sheet.sheet_name == "4月总体"
    assert sheet.row_count == 2
    assert sheet.column_count == 8
    assert sheet.columns[0].column_name == "SourceID"
    assert sheet.rows[0]["SourceID"] == "s1"


def test_inspect_workbook_handles_shared_strings_multiple_sheets_and_sparse_wide_rows(tmp_path):
    workbook = make_complex_excel_fixture(tmp_path / "complex.xlsx")
    result = inspect_workbook(workbook)

    assert [sheet.sheet_name for sheet in result.sheets] == ["AA列测试", "共享字符串"]

    wide_sheet = result.sheets[0]
    assert wide_sheet.column_count == 27
    assert wide_sheet.columns[26].column_name == "AA列"
    assert wide_sheet.rows[0]["SourceID"] == "s-aa-1"
    assert wide_sheet.rows[0]["缺失列"] is None
    assert wide_sheet.rows[0]["AA列"] == 42
    assert wide_sheet.rows[1]["缺失列"] == "present"

    shared_sheet = result.sheets[1]
    assert shared_sheet.rows[0]["SourceID"] == "s-shared"
    assert shared_sheet.rows[0]["来自共享字符串"] == "共享字符串值"


def test_inspect_workbook_sheet_hashes_are_stable_and_profile_is_json_serializable(tmp_path):
    workbook = make_complex_excel_fixture(tmp_path / "complex.xlsx")

    first = inspect_workbook(workbook)
    second = inspect_workbook(workbook)

    assert [sheet.sheet_sha256 for sheet in first.sheets] == [
        sheet.sheet_sha256 for sheet in second.sheets
    ]
    json.dumps(asdict(first), ensure_ascii=False)
