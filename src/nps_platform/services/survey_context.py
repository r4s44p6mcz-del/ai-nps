from __future__ import annotations

from collections import defaultdict
from typing import Any

from sqlalchemy import func, select

from nps_platform.api.db_readers import branch_condition_label
from nps_platform.constants import RESPONSE_MONTH_COLUMN
from nps_platform.db import make_session_factory
from nps_platform.models.core import (
    QuestionEdge,
    QuestionNode,
    QuestionOption,
    Response,
    ResponseNodeState,
    SurveyQuestionLink,
)
from nps_platform.schemas.workbench import (
    SurveyChangeRecord,
    SurveyContextResponse,
    SurveyGraph,
    SurveyGraphEdge,
    SurveyGraphNode,
    SurveyOriginalQuestion,
    SurveyOriginalSection,
)


class SurveyContextService:
    def __init__(self, database_url: str):
        self.session_factory = make_session_factory(database_url)

    def get_context(self, period_key: str) -> SurveyContextResponse:
        with self.session_factory() as session:
            response_ids = self._response_id_select(period_key)
            survey_version_ids = list(
                session.scalars(
                    select(Response.survey_version_id)
                    .where(Response.id.in_(response_ids))
                    .distinct()
                    .order_by(Response.survey_version_id)
                )
            )
            if not survey_version_ids:
                raise ValueError(f"Unknown period_key: {period_key}")

            nodes = list(
                session.scalars(
                    select(QuestionNode)
                    .where(QuestionNode.survey_version_id.in_(survey_version_ids))
                    .order_by(QuestionNode.survey_version_id, QuestionNode.ordinal)
                )
            )
            node_ids = [node.id for node in nodes]
            options_by_node = self._options_by_node(session, node_ids)
            reached_by_node = self._reached_by_node(session, response_ids, node_ids)
            edges = (
                list(
                    session.scalars(
                        select(QuestionEdge)
                        .where(
                            QuestionEdge.survey_version_id.in_(survey_version_ids),
                            QuestionEdge.source_question_id.in_(node_ids),
                            QuestionEdge.target_question_id.in_(node_ids),
                        )
                        .order_by(QuestionEdge.survey_version_id)
                    )
                )
                if node_ids
                else []
            )
            links = (
                list(
                    session.scalars(
                        select(SurveyQuestionLink)
                        .where(
                            SurveyQuestionLink.source_question_id.in_(node_ids),
                            SurveyQuestionLink.target_question_id.in_(node_ids),
                        )
                        .order_by(SurveyQuestionLink.link_type)
                    )
                )
                if node_ids
                else []
            )

            return SurveyContextResponse(
                period_key=period_key,
                original_sections=self._sections(nodes, options_by_node, reached_by_node),
                graph=SurveyGraph(
                    nodes=[
                        SurveyGraphNode(
                            id=node.id,
                            label=node.display_name,
                            analysis_level=node.analysis_level,
                            business_domain=node.business_domain or node.module,
                        )
                        for node in nodes
                    ],
                    edges=[
                        SurveyGraphEdge(
                            source=edge.source_question_id,
                            target=edge.target_question_id,
                            label=branch_condition_label(edge.condition_json),
                            condition=edge.condition_json,
                        )
                        for edge in edges
                    ],
                ),
                change_history=[self._change_record(link) for link in links],
            )

    def _sections(
        self,
        nodes: list[QuestionNode],
        options_by_node: dict[str, list[str]],
        reached_by_node: dict[str, int],
    ) -> list[SurveyOriginalSection]:
        questions_by_module: dict[str, list[SurveyOriginalQuestion]] = defaultdict(list)
        for node in nodes:
            questions_by_module[node.module].append(
                SurveyOriginalQuestion(
                    question_id=node.id,
                    display_name=node.display_name,
                    question_type=node.question_type,
                    options=options_by_node.get(node.id, []),
                    survey_path=list(node.survey_path_json or [node.display_name]),
                    reached_count=reached_by_node.get(node.id, 0),
                )
            )
        return [
            SurveyOriginalSection(
                section_key=module,
                display_name=module,
                questions=questions,
            )
            for module, questions in questions_by_module.items()
        ]

    def _options_by_node(self, session, node_ids: list[str]) -> dict[str, list[str]]:
        if not node_ids:
            return {}
        rows = session.execute(
            select(QuestionOption.question_node_id, QuestionOption.option_label)
            .where(QuestionOption.question_node_id.in_(node_ids))
            .order_by(QuestionOption.question_node_id, QuestionOption.ordinal)
        ).all()
        options_by_node: dict[str, list[str]] = defaultdict(list)
        for question_node_id, option_label in rows:
            options_by_node[question_node_id].append(option_label)
        return dict(options_by_node)

    def _reached_by_node(self, session, response_ids, node_ids: list[str]) -> dict[str, int]:
        if not node_ids:
            return {}
        rows = session.execute(
            select(ResponseNodeState.question_node_id, func.count(ResponseNodeState.id))
            .where(
                ResponseNodeState.response_id.in_(response_ids),
                ResponseNodeState.question_node_id.in_(node_ids),
            )
            .group_by(ResponseNodeState.question_node_id)
        ).all()
        return {question_node_id: count for question_node_id, count in rows}

    def _change_record(self, link: SurveyQuestionLink) -> SurveyChangeRecord:
        evidence: dict[str, Any] = link.evidence_json or {}
        summary = evidence.get("summary") or evidence.get("evidence_summary") or link.link_type
        return SurveyChangeRecord(
            change_type=link.link_type,
            source_question_id=link.source_question_id,
            target_question_id=link.target_question_id,
            summary=str(summary),
            confidence=link.confidence,
        )

    @staticmethod
    def _response_id_select(period_key: str):
        return select(Response.id).where(
            Response.attributes_json.op("->>")(RESPONSE_MONTH_COLUMN) == period_key
        )
