from __future__ import annotations

from collections import Counter

from sqlalchemy import func, select

from nps_platform.api.db_readers import branch_condition_label
from nps_platform.constants import RESPONSE_MONTH_COLUMN
from nps_platform.db import make_session_factory
from nps_platform.models.core import (
    AnswerChoice,
    AnswerScore,
    AnswerText,
    QuestionEdge,
    QuestionNode,
    Response,
    ResponseNodeState,
    SurveyVersion,
)
from nps_platform.models.raw import ImportSheet
from nps_platform.models.analytics import EvidenceItem, IssueCandidate
from nps_platform.models.semantic import AnalysisSubject
from nps_platform.schemas.workbench import (
    AnswerBundleResponse,
    EvidenceSetResponse,
    ModuleSummary,
    QuestionSummary,
    ScopeSummary,
    SurveyEdgeSummary,
    SurveyTreeResponse,
)
from nps_platform.services.analysis_tools import available_tools
from nps_platform.services.bundles import (
    choice_summary,
    get_question_node,
    node_state_summary,
    score_summary,
    text_summary,
)


class WorkbenchService:
    def __init__(self, database_url: str):
        self.session_factory = make_session_factory(database_url)

    def list_scopes(self) -> list[ScopeSummary]:
        with self.session_factory() as session:
            rows = session.execute(
                select(SurveyVersion, ImportSheet)
                .join(ImportSheet, SurveyVersion.import_sheet_id == ImportSheet.id)
                .order_by(SurveyVersion.period_key, ImportSheet.sheet_name)
            ).all()
            scopes: list[ScopeSummary] = []
            for survey_version, import_sheet in rows:
                question_count = session.scalar(
                    select(func.count(QuestionNode.id)).where(
                        QuestionNode.survey_version_id == survey_version.id
                    )
                ) or 0
                module_count = session.scalar(
                    select(func.count(func.distinct(QuestionNode.module))).where(
                        QuestionNode.survey_version_id == survey_version.id
                    )
                ) or 0
                month_expr = self._month_expr()
                month_rows = session.execute(
                    select(month_expr.label("period_key"), func.count(Response.id))
                    .where(Response.survey_version_id == survey_version.id)
                    .where(month_expr.is_not(None))
                    .where(month_expr != "")
                    .group_by(month_expr)
                    .order_by(month_expr)
                ).all()
                if not month_rows:
                    response_count = session.scalar(
                        select(func.count(Response.id)).where(
                            Response.survey_version_id == survey_version.id
                        )
                    ) or 0
                    month_rows = [(survey_version.period_key, response_count)]

                for period_key, response_count in month_rows:
                    scopes.append(
                        ScopeSummary(
                            scope_id=self._scope_id(survey_version.id, period_key),
                            period_key=period_key,
                            sheet_name=import_sheet.sheet_name,
                            survey_version_id=survey_version.id,
                            response_count=response_count,
                            module_count=module_count,
                            question_count=question_count,
                            data_quality_warnings=[],
                        )
                    )
            return scopes

    def get_scope(self, scope_id: str) -> ScopeSummary:
        for scope in self.list_scopes():
            if scope.scope_id == scope_id:
                return scope
        raise ValueError(f"Unknown scope_id: {scope_id}")

    def list_modules(self, scope_id: str) -> list[ModuleSummary]:
        scope = self.get_scope(scope_id)
        with self.session_factory() as session:
            modules = session.scalars(
                select(QuestionNode.module).where(
                    QuestionNode.survey_version_id == scope.survey_version_id
                )
            ).all()
        counts = Counter(modules)
        return [
            ModuleSummary(
                module_key=module,
                display_name=module,
                question_count=count,
            )
            for module, count in sorted(counts.items())
        ]

    def list_questions(
        self,
        scope_id: str,
        module_key: str | None = None,
    ) -> list[QuestionSummary]:
        scope = self.get_scope(scope_id)
        with self.session_factory() as session:
            response_ids = self._response_id_select(scope)
            statement = (
                select(QuestionNode)
                .where(QuestionNode.survey_version_id == scope.survey_version_id)
                .order_by(QuestionNode.ordinal)
            )
            if module_key is not None:
                statement = statement.where(QuestionNode.module == module_key)
            nodes = session.scalars(statement).all()
            return [self._question_summary(session, node, response_ids) for node in nodes]

    def get_survey_tree(self, scope_id: str) -> SurveyTreeResponse:
        scope = self.get_scope(scope_id)
        nodes = self.list_questions(scope_id)
        with self.session_factory() as session:
            edges = session.scalars(
                select(QuestionEdge)
                .where(QuestionEdge.survey_version_id == scope.survey_version_id)
                .where(QuestionEdge.edge_type == "branch_condition")
            ).all()
        return SurveyTreeResponse(
            scope=scope,
            nodes=nodes,
            edges=[
                SurveyEdgeSummary(
                    source_question_id=edge.source_question_id,
                    target_question_id=edge.target_question_id,
                    label=branch_condition_label(edge.condition_json),
                    condition=edge.condition_json,
                )
                for edge in edges
            ],
        )

    def get_answer_bundle(self, scope_id: str, question_id: str) -> AnswerBundleResponse:
        scope = self.get_scope(scope_id)
        with self.session_factory() as session:
            response_ids = self._response_id_select(scope)
            node = get_question_node(session, question_id)
            if node.survey_version_id != scope.survey_version_id:
                raise ValueError(f"Question {question_id} is outside scope {scope_id}")
            question = self._question_summary(session, node, response_ids)
            upstream_edges = session.scalars(
                select(QuestionEdge)
                .where(QuestionEdge.survey_version_id == scope.survey_version_id)
                .where(QuestionEdge.target_question_id == question_id)
            ).all()
            downstream_edges = session.scalars(
                select(QuestionEdge)
                .where(QuestionEdge.survey_version_id == scope.survey_version_id)
                .where(QuestionEdge.source_question_id == question_id)
            ).all()
            downstream_ids = [edge.target_question_id for edge in downstream_edges]
            downstream_nodes = (
                session.scalars(select(QuestionNode).where(QuestionNode.id.in_(downstream_ids))).all()
                if downstream_ids
                else []
            )
            downstream_by_id = {node.id: node for node in downstream_nodes}
            scores = score_summary(session, question_id, response_ids)
            choices = choice_summary(session, question_id, response_ids)
            texts = text_summary(session, question_id, response_id_select=response_ids)
            states = node_state_summary(session, question_id, response_ids)
            tools = available_tools(
                has_score=scores.get("n", 0) > 0,
                choices=choices,
                texts=texts,
            )
            return AnswerBundleResponse(
                scope=scope,
                question=question,
                upstream_path=[
                    SurveyEdgeSummary(
                        source_question_id=edge.source_question_id,
                        target_question_id=edge.target_question_id,
                        label=branch_condition_label(edge.condition_json),
                        condition=edge.condition_json,
                    )
                    for edge in upstream_edges
                ],
                downstream_questions=[
                    self._question_summary(session, downstream_by_id[question_id], response_ids)
                    for question_id in downstream_ids
                    if question_id in downstream_by_id
                ],
                score_summary=scores,
                choice_summary=choices,
                text_summary=texts,
                node_state=states,
                available_tools=tools,
            )

    def get_evidence_set(self, scope_id: str) -> EvidenceSetResponse:
        scope = self.get_scope(scope_id)
        with self.session_factory() as session:
            subjects = session.scalars(select(AnalysisSubject)).all()
            evidence_rows = []
            issue_rows = []
            for subject in subjects:
                evidence_rows.extend(
                    [
                        {
                            "subject_key": subject.natural_key,
                            "evidence_type": item.evidence_type,
                            "support_status": item.support_status,
                            "summary": item.summary,
                            "payload": item.payload_json,
                        }
                        for item in session.scalars(
                            select(EvidenceItem).where(
                                EvidenceItem.analysis_subject_id == subject.id
                            )
                        )
                    ]
                )
                issue_rows.extend(
                    [
                        {
                            "subject_key": subject.natural_key,
                            "issue_candidate_id": item.id,
                            "title": item.title,
                            "payload": item.payload_json,
                        }
                        for item in session.scalars(
                            select(IssueCandidate).where(
                                IssueCandidate.analysis_subject_id == subject.id
                            )
                        )
                    ]
                )
        return EvidenceSetResponse(
            scope=scope,
            subject_key=scope.scope_id,
            evidence=evidence_rows,
            issue_candidates=issue_rows,
        )

    def _question_summary(self, session, node: QuestionNode, response_id_select=None) -> QuestionSummary:
        score_statement = select(func.count(AnswerScore.id)).where(AnswerScore.question_node_id == node.id)
        choice_statement = select(func.count(AnswerChoice.id)).where(AnswerChoice.question_node_id == node.id)
        text_statement = select(func.count(AnswerText.id)).where(AnswerText.question_node_id == node.id)
        state_statement = (
            select(ResponseNodeState.state, func.count(ResponseNodeState.id))
            .where(ResponseNodeState.question_node_id == node.id)
            .group_by(ResponseNodeState.state)
        )
        if response_id_select is not None:
            score_statement = score_statement.where(AnswerScore.response_id.in_(response_id_select))
            choice_statement = choice_statement.where(AnswerChoice.response_id.in_(response_id_select))
            text_statement = text_statement.where(AnswerText.response_id.in_(response_id_select))
            state_statement = state_statement.where(ResponseNodeState.response_id.in_(response_id_select))
        score_count = session.scalar(score_statement) or 0
        choice_count = session.scalar(choice_statement) or 0
        text_count = session.scalar(text_statement) or 0
        state_counts = {state: count for state, count in session.execute(state_statement).all()}
        reached_count = sum(state_counts.values())
        answered_count = state_counts.get("answered", 0)
        return QuestionSummary(
            question_id=node.id,
            display_name=node.display_name,
            source_column=node.source_column,
            module=node.module,
            question_type=node.question_type,
            has_score=score_count > 0,
            has_choice=choice_count > 0,
            has_text=text_count > 0,
            reached_count=reached_count,
            answered_count=answered_count,
        )

    def _response_id_select(self, scope: ScopeSummary):
        statement = select(Response.id).where(Response.survey_version_id == scope.survey_version_id)
        if ":month:" in scope.scope_id:
            statement = statement.where(self._month_expr() == scope.period_key)
        return statement

    @staticmethod
    def _month_expr():
        return Response.attributes_json.op("->>")(RESPONSE_MONTH_COLUMN)

    @staticmethod
    def _scope_id(survey_version_id: str, period_key: str) -> str:
        return f"{survey_version_id}:month:{period_key}"
