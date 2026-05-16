from uuid import uuid4

from sqlalchemy import delete, select

from nps_platform.config import Settings
from nps_platform.constants import RESPONSE_MONTH_COLUMN
from nps_platform.db import make_session_factory
from nps_platform.models.core import (
    QuestionEdge,
    QuestionNode,
    Response,
    SurveyQuestionLink,
    SurveyVersion,
)
from nps_platform.services.months import MonthService
from nps_platform.services.survey_context import SurveyContextService


def test_survey_context_has_original_view_and_path_graph():
    period_key = MonthService(Settings().database_url).list_months()[0].period_key
    service = SurveyContextService(Settings().database_url)

    context = service.get_context(period_key)

    assert context.period_key == period_key
    assert context.original_sections
    assert context.graph.nodes
    assert context.graph.edges
    assert isinstance(context.change_history, list)


def test_survey_context_scopes_graph_and_change_history_to_period_nodes():
    settings = Settings()
    period_key = MonthService(settings.database_url).list_months()[0].period_key
    allowed_question_ids = _allowed_question_ids(settings.database_url, period_key)
    contaminating_ids = _insert_cross_period_relationships(settings.database_url, period_key)
    service = SurveyContextService(settings.database_url)

    try:
        context = service.get_context(period_key)

        assert context.graph.edges
        assert all(edge.source in allowed_question_ids for edge in context.graph.edges)
        assert all(edge.target in allowed_question_ids for edge in context.graph.edges)
        assert all(
            record.source_question_id in allowed_question_ids
            and record.target_question_id in allowed_question_ids
            for record in context.change_history
        )
    finally:
        _delete_cross_period_relationships(settings.database_url, contaminating_ids)


def _allowed_survey_version_ids(database_url: str, period_key: str) -> list[str]:
    session_factory = make_session_factory(database_url)
    with session_factory() as session:
        month_expr = Response.attributes_json.op("->>")(RESPONSE_MONTH_COLUMN)
        return list(
            session.scalars(
                select(Response.survey_version_id)
                .where(month_expr == period_key)
                .distinct()
            )
        )


def _allowed_question_ids(database_url: str, period_key: str) -> set[str]:
    survey_version_ids = _allowed_survey_version_ids(database_url, period_key)
    session_factory = make_session_factory(database_url)
    with session_factory() as session:
        return set(
            session.scalars(
                select(QuestionNode.id).where(
                    QuestionNode.survey_version_id.in_(survey_version_ids)
                )
            )
        )


def _insert_cross_period_relationships(database_url: str, period_key: str) -> dict[str, list[str]]:
    session_factory = make_session_factory(database_url)
    with session_factory() as session:
        allowed_version_ids = _allowed_survey_version_ids(database_url, period_key)
        allowed_question = session.scalar(
            select(QuestionNode)
            .where(QuestionNode.survey_version_id.in_(allowed_version_ids))
            .order_by(QuestionNode.ordinal)
            .limit(1)
        )
        assert allowed_question is not None
        import_sheet_id = session.scalar(select(SurveyVersion.import_sheet_id).limit(1))
        assert import_sheet_id is not None
        contaminating_version = SurveyVersion(
            import_sheet_id=import_sheet_id,
            version_key=f"test-context-contaminant-{uuid4()}",
            period_key="test-contaminant",
        )
        session.add(contaminating_version)
        session.flush()
        contaminating_question = QuestionNode(
            survey_version_id=contaminating_version.id,
            source_column=f"test-context-contaminant-{uuid4()}",
            display_name="测试跨版本污染题目",
            module="测试",
            question_type="single",
            ordinal=999999,
            analysis_level="question",
        )
        session.add(contaminating_question)
        session.flush()
        outgoing_edge = QuestionEdge(
            survey_version_id=allowed_question.survey_version_id,
            source_question_id=allowed_question.id,
            target_question_id=contaminating_question.id,
            edge_type="test-contamination",
            condition_json={"test": "cross-version"},
        )
        incoming_edge = QuestionEdge(
            survey_version_id=allowed_question.survey_version_id,
            source_question_id=contaminating_question.id,
            target_question_id=allowed_question.id,
            edge_type="test-contamination",
            condition_json={"test": "cross-version-reverse"},
        )
        outgoing_link = SurveyQuestionLink(
            source_question_id=allowed_question.id,
            target_question_id=contaminating_question.id,
            link_type=f"test-contamination-{uuid4()}",
            confidence=1.0,
            evidence_json={"summary": "测试跨版本污染关系"},
        )
        incoming_link = SurveyQuestionLink(
            source_question_id=contaminating_question.id,
            target_question_id=allowed_question.id,
            link_type=f"test-contamination-{uuid4()}",
            confidence=1.0,
            evidence_json={"summary": "测试反向跨版本污染关系"},
        )
        session.add_all([outgoing_edge, incoming_edge, outgoing_link, incoming_link])
        session.flush()
        ids = {
            "edge_ids": [outgoing_edge.id, incoming_edge.id],
            "link_ids": [outgoing_link.id, incoming_link.id],
            "question_ids": [contaminating_question.id],
            "version_ids": [contaminating_version.id],
        }
        session.commit()
        return ids


def _delete_cross_period_relationships(database_url: str, ids: dict[str, list[str]]) -> None:
    session_factory = make_session_factory(database_url)
    with session_factory() as session:
        session.execute(delete(QuestionEdge).where(QuestionEdge.id.in_(ids["edge_ids"])))
        session.execute(
            delete(SurveyQuestionLink).where(SurveyQuestionLink.id.in_(ids["link_ids"]))
        )
        session.execute(delete(QuestionNode).where(QuestionNode.id.in_(ids["question_ids"])))
        session.execute(delete(SurveyVersion).where(SurveyVersion.id.in_(ids["version_ids"])))
        session.commit()
