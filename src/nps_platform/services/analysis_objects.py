from __future__ import annotations

from sqlalchemy import func, select

from nps_platform.constants import RESPONSE_MONTH_COLUMN
from nps_platform.db import make_session_factory
from nps_platform.models.core import (
    AnswerChoice,
    AnswerScore,
    AnswerText,
    QuestionNode,
    Response,
    ResponseNodeState,
)
from nps_platform.schemas.workbench import AnalysisObjectSummary


class AnalysisObjectService:
    def __init__(self, database_url: str):
        self.session_factory = make_session_factory(database_url)

    def list_objects(self, period_key: str) -> list[AnalysisObjectSummary]:
        with self.session_factory() as session:
            month_expr = Response.attributes_json.op("->>")(RESPONSE_MONTH_COLUMN)
            survey_version_ids = session.scalars(
                select(Response.survey_version_id).where(month_expr == period_key).distinct()
            ).all()
            if not survey_version_ids:
                return []
            response_ids = select(Response.id).where(month_expr == period_key)
            nodes = session.scalars(
                select(QuestionNode)
                .where(QuestionNode.survey_version_id.in_(survey_version_ids))
                .order_by(QuestionNode.ordinal)
            ).all()
            eligible_nodes = [
                node
                for node in nodes
                if node.analysis_level
                in {"overall", "board", "sub_domain", "question", "text_question"}
            ]
            node_ids = [node.id for node in eligible_nodes]
            score_counts = self._answer_counts(session, AnswerScore, response_ids, node_ids)
            choice_counts = self._answer_counts(session, AnswerChoice, response_ids, node_ids)
            text_counts = self._answer_counts(session, AnswerText, response_ids, node_ids)
            state_counts = self._state_counts(session, response_ids, node_ids)
            parent_ids = {
                node.id: node.parent_question_id for node in nodes if node.parent_question_id
            }
            return [
                self._summary(
                    node,
                    parent_ids.get(node.id),
                    score_counts.get(node.id, 0),
                    choice_counts.get(node.id, 0),
                    text_counts.get(node.id, 0),
                    state_counts.get(node.id, {}),
                )
                for node in eligible_nodes
            ]

    def _summary(
        self,
        node: QuestionNode,
        parent_id: str | None,
        score_count: int,
        choice_count: int,
        text_count: int,
        state_counts: dict[str, int],
    ) -> AnalysisObjectSummary:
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

    @staticmethod
    def _answer_counts(session, model, response_ids, node_ids: list[str]) -> dict[str, int]:
        if not node_ids:
            return {}
        rows = session.execute(
            select(model.question_node_id, func.count(model.id))
            .where(
                model.question_node_id.in_(node_ids),
                model.response_id.in_(response_ids),
            )
            .group_by(model.question_node_id)
        ).all()
        return {question_node_id: count for question_node_id, count in rows}

    @staticmethod
    def _state_counts(session, response_ids, node_ids: list[str]) -> dict[str, dict[str, int]]:
        if not node_ids:
            return {}
        state_rows = session.execute(
            select(
                ResponseNodeState.question_node_id,
                ResponseNodeState.state,
                func.count(ResponseNodeState.id),
            )
            .where(
                ResponseNodeState.question_node_id.in_(node_ids),
                ResponseNodeState.response_id.in_(response_ids),
            )
            .group_by(ResponseNodeState.question_node_id, ResponseNodeState.state)
        ).all()
        counts: dict[str, dict[str, int]] = {}
        for question_node_id, state, count in state_rows:
            counts.setdefault(question_node_id, {})[state] = count
        return counts
