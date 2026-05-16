from nps_platform.db import Base
from nps_platform.models import analytics, ai, core, raw, semantic


def test_expected_tables_are_registered():
    assert raw.ImportFile.__tablename__ == "import_file"
    assert core.QuestionNode.__tablename__ == "question_node"
    assert semantic.AnalysisEdge.__tablename__ == "analysis_edge"
    assert ai.LlmTask.__tablename__ == "llm_task"
    assert analytics.IssueCard.__tablename__ == "issue_card"
    assert "raw.import_file" in {f"{t.schema}.{t.name}" for t in Base.metadata.sorted_tables}
