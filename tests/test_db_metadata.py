import importlib.util
from pathlib import Path

from sqlalchemy import UniqueConstraint

from nps_platform.db import Base
from nps_platform.models import ai, analytics, core, raw, semantic
from nps_platform.models.ai import LlmRawOutput
from nps_platform.models.core import QuestionNode, SurveyQuestionLink


def test_expected_tables_are_registered():
    assert raw.ImportFile.__tablename__ == "import_file"
    assert core.QuestionNode.__tablename__ == "question_node"
    assert semantic.AnalysisEdge.__tablename__ == "analysis_edge"
    assert ai.LlmTask.__tablename__ == "llm_task"
    assert analytics.IssueCard.__tablename__ == "issue_card"
    assert "raw.import_file" in {f"{t.schema}.{t.name}" for t in Base.metadata.sorted_tables}


def test_question_node_has_p0_analysis_contract_columns():
    columns = QuestionNode.__table__.columns

    assert "analysis_level" in columns
    assert "parent_question_id" in columns
    assert "comparable_group" in columns
    assert "business_domain" in columns
    assert "survey_path_json" in columns


def test_question_node_p0_columns_have_defaults():
    columns = QuestionNode.__table__.columns

    analysis_level = columns["analysis_level"]
    assert analysis_level.nullable is False
    assert analysis_level.default is not None
    assert analysis_level.server_default is not None
    assert "question" in str(analysis_level.server_default.arg)

    survey_path_json = columns["survey_path_json"]
    assert survey_path_json.nullable is False
    assert survey_path_json.default is not None
    assert survey_path_json.server_default is not None
    assert "[]" in str(survey_path_json.server_default.arg)


def test_question_node_parent_question_foreign_key_is_named():
    foreign_keys = QuestionNode.__table__.columns["parent_question_id"].foreign_keys

    assert len(foreign_keys) == 1

    foreign_key = next(iter(foreign_keys))
    assert foreign_key.constraint.name == "fk_question_node_parent_question_id"


def test_survey_question_link_table_exists():
    assert SurveyQuestionLink.__tablename__ == "survey_question_link"
    columns = SurveyQuestionLink.__table__.columns

    assert "source_question_id" in columns
    assert "target_question_id" in columns
    assert "link_type" in columns
    assert "confidence" in columns
    assert "evidence_json" in columns


def test_survey_question_link_has_unique_contract():
    unique_constraints = [
        constraint
        for constraint in SurveyQuestionLink.__table_args__
        if isinstance(constraint, UniqueConstraint)
    ]

    assert any(
        [column.name for column in constraint.columns]
        == ["source_question_id", "target_question_id", "link_type"]
        for constraint in unique_constraints
    )


def test_survey_question_link_has_target_index():
    indexes = SurveyQuestionLink.__table__.indexes

    assert any(
        index.name == "ix_survey_question_link_target"
        and [column.name for column in index.columns] == ["target_question_id"]
        for index in indexes
    )


def test_survey_question_link_question_foreign_keys():
    columns = SurveyQuestionLink.__table__.columns

    for column_name in ["source_question_id", "target_question_id"]:
        foreign_keys = columns[column_name].foreign_keys
        assert len(foreign_keys) == 1

        foreign_key = next(iter(foreign_keys))
        assert foreign_key.column.table.schema == "core"
        assert foreign_key.column.table.name == "question_node"
        assert foreign_key.column.name == "id"


def test_llm_raw_output_has_created_at_for_harness_selection_policy():
    columns = LlmRawOutput.__table__.columns

    assert "created_at" in columns
    assert columns["created_at"].nullable is False
    assert columns["created_at"].default is not None


def test_p0_migration_normalizes_existing_parent_question_foreign_key(monkeypatch):
    migration_path = (
        Path(__file__).resolve().parents[1]
        / "alembic"
        / "versions"
        / "20260516_0002_p0_analysis_contract.py"
    )
    spec = importlib.util.spec_from_file_location("p0_analysis_contract_migration", migration_path)
    migration = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(migration)

    operations = []
    monkeypatch.setattr(
        migration,
        "_parent_question_fk_name",
        lambda inspector: "question_node_parent_question_id_fkey",
    )
    monkeypatch.setattr(
        migration.op,
        "drop_constraint",
        lambda *args, **kwargs: operations.append(("drop_constraint", args, kwargs)),
    )
    monkeypatch.setattr(
        migration.op,
        "create_foreign_key",
        lambda *args, **kwargs: operations.append(("create_foreign_key", args, kwargs)),
    )

    migration._normalize_parent_question_fk(object())

    assert operations == [
        (
            "drop_constraint",
            ("question_node_parent_question_id_fkey", "question_node"),
            {"schema": "core", "type_": "foreignkey"},
        ),
        (
            "create_foreign_key",
            (
                "fk_question_node_parent_question_id",
                "question_node",
                "question_node",
                ["parent_question_id"],
                ["id"],
            ),
            {"source_schema": "core", "referent_schema": "core"},
        ),
    ]
