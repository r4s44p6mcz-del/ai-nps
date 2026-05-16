from nps_platform.db import Base
from nps_platform.models.core import QuestionNode, SurveyQuestionLink
from nps_platform.models import analytics, ai, core, raw, semantic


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


def test_survey_question_link_table_exists():
    assert SurveyQuestionLink.__tablename__ == "survey_question_link"
    columns = SurveyQuestionLink.__table__.columns

    assert "source_question_id" in columns
    assert "target_question_id" in columns
    assert "link_type" in columns
    assert "confidence" in columns
    assert "evidence_json" in columns
