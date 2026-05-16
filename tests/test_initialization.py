import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nps_platform.config import Settings
from nps_platform.importers.excel_importer import inspect_workbook
from nps_platform.initialization import (
    _attribute_values,
    _period_display_name,
    build_initialization_preview,
    reset_nps_data,
    resolve_llm_resource,
)
from tests.fixtures.make_excel_fixture import make_complex_excel_fixture, make_excel_fixture
from tests.test_config import clear_settings_env


def test_resolve_llm_resource_prefers_deepseek_when_key_is_configured(monkeypatch):
    clear_settings_env(monkeypatch)
    monkeypatch.setenv("DEEPSEEK_API_KEY", "sk-test-secret-123456")
    monkeypatch.setenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
    monkeypatch.setenv("DEEPSEEK_MODEL", "deepseek-v4-flash")
    monkeypatch.setenv("DEEPSEEK_MODEL_ADV", "deepseek-v4-pro")

    resource = resolve_llm_resource(Settings())

    assert resource["provider"] == "deepseek"
    assert resource["model_name"] == "deepseek-v4-flash"
    assert resource["capability"]["advanced_model_name"] == "deepseek-v4-pro"
    assert resource["capability"]["api_key_configured"] is True
    assert "sk-test-secret-123456" not in json.dumps(resource, ensure_ascii=False)


def test_build_initialization_preview_counts_raw_survey_and_llm_units(tmp_path):
    workbook = inspect_workbook(make_excel_fixture(tmp_path / "fixture.xlsx"))

    preview = build_initialization_preview(workbook, sheet_name="4月总体", period_key="2026-04")

    assert preview["raw"]["sheet_count"] == 1
    assert preview["raw"]["row_count"] == 2
    assert preview["raw"]["column_count"] == 8
    assert preview["survey"]["question_node_count"] == 8
    assert preview["survey"]["edge_count"] == 5
    assert preview["analysis"]["period_key"] == "2026-04"
    assert preview["analysis"]["llm_subjective_text_count"] == 1


def test_period_display_name_does_not_force_april_label_for_non_month_scope():
    assert _period_display_name("90d") == "90d"
    assert _period_display_name("2026-04") == "2026年04月"


def test_initialization_preview_counts_only_selected_sheet_as_import_scope(tmp_path):
    workbook = inspect_workbook(make_complex_excel_fixture(tmp_path / "complex.xlsx"))

    preview = build_initialization_preview(workbook, sheet_name="AA列测试", period_key="90d")

    assert preview["raw"]["sheet_count"] == 1
    assert preview["raw"]["row_count"] == 2
    assert preview["raw"]["column_count"] == 27
    assert preview["raw"]["analysis_sheet_row_count"] == 2


def test_reset_nps_data_uses_single_truncate_statement_for_full_reload():
    class FakeSession:
        def __init__(self):
            self.statements = []

        def execute(self, statement):
            self.statements.append(str(statement))

    session = FakeSession()

    reset_nps_data(session)

    assert len(session.statements) == 1
    statement = session.statements[0]
    assert statement.startswith("TRUNCATE TABLE")
    assert "raw.import_file" in statement
    assert "core.response" in statement
    assert "ai.pipeline_definition" in statement
    assert "RESTART IDENTITY CASCADE" in statement


def test_response_attributes_keep_submission_month_even_when_it_is_a_node(tmp_path):
    workbook = inspect_workbook(make_excel_fixture(tmp_path / "fixture.xlsx"))
    sheet = workbook.sheets[0]
    row = {**sheet.rows[0], "提交月份": "2026-04"}
    preview = build_initialization_preview(workbook, sheet_name="4月总体", period_key="fixture")
    assert preview["survey"]["question_node_count"] == 8

    class Structure:
        nodes = [
            type("Node", (), {"source_column": column})()
            for column in [*row.keys()]
        ]

    attributes = _attribute_values(row, Structure())

    assert attributes["提交月份"] == "2026-04"
