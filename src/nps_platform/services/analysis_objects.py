from __future__ import annotations

from sqlalchemy import func, select

from nps_platform.constants import RESPONSE_MONTH_COLUMN
from nps_platform.db import make_session_factory
from nps_platform.models.core import AnswerChoice, AnswerScore, AnswerText, QuestionNode, Response, ResponseNodeState
from nps_platform.schemas.workbench import AnalysisObjectSummary


class AnalysisObjectService:
    def __init__(self, database_url: str):
        self.session_factory = make_session_factory(database_url)

    def list_objects(self, period_key: str) -> list[AnalysisObjectSummary]:
        with self.session_factory() as session:
            month_expr = Response.attributes_json.op("->>")(RESPONSE_MONTH_COLUMN)
            survey_version_ids = session.scalars(
                select(Response.survey_version_id)
                .where(month_expr == period_key)
                .distinct()
            ).all()
            if not survey_version_ids:
                return []
            response_ids = select(Response.id).where(
                month_expr == period_key
            )
            nodes = session.scalars(
                select(QuestionNode)
                .where(QuestionNode.survey_version_id.in_(survey_version_ids))
                .order_by(QuestionNode.ordinal)
            ).all()
            parent_ids = {
                node.id: node.parent_question_id
                for node in nodes
                if node.parent_question_id
            }
            return [
                self._summary(session, node, response_ids, parent_ids.get(node.id))
                for node in nodes
                if node.analysis_level in {"overall", "board", "sub_domain", "question", "text_question"}
            ]

    def _summary(self, session, node: QuestionNode, response_ids, parent_id: str | None) -> AnalysisObjectSummary:
        score_count = session.scalar(
            select(func.count(AnswerScore.id)).where(
                AnswerScore.question_node_id == node.id,
                AnswerScore.response_id.in_(response_ids),
            )
        ) or 0
        choice_count = session.scalar(
            select(func.count(AnswerChoice.id)).where(
                AnswerChoice.question_node_id == node.id,
                AnswerChoice.response_id.in_(response_ids),
            )
        ) or 0
        text_count = session.scalar(
            select(func.count(AnswerText.id)).where(
                AnswerText.question_node_id == node.id,
                AnswerText.response_id.in_(response_ids),
            )
        ) or 0
        state_rows = session.execute(
            select(ResponseNodeState.state, func.count(ResponseNodeState.id))
            .where(
                ResponseNodeState.question_node_id == node.id,
                ResponseNodeState.response_id.in_(response_ids),
            )
            .group_by(ResponseNodeState.state)
        ).all()
        state_counts = {state: count for state, count in state_rows}
        return AnalysisObjectSummary(
            object_id=node.id,
            question_id=node.id,
            display_name=node.display_name,
            analysis_level=node.analysis_level,
            parent_object_id=parent_id,
            comparable_group=node.comparable_group or f"{node.module}:question",
            business_domain=node.business_domain or node.module,
            survey_path=node.survey_path_json or [node.display_name],
            has_score=score_count > 0,
            has_choice=choice_count > 0,
            has_text=text_count > 0,
            reached_count=sum(state_counts.values()),
            answered_count=state_counts.get("answered", 0),
        )
