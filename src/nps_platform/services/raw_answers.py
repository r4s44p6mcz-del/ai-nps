from __future__ import annotations

from collections import defaultdict

from sqlalchemy import func, select

from nps_platform.constants import RESPONSE_MONTH_COLUMN
from nps_platform.db import make_session_factory
from nps_platform.models.core import (
    AnswerChoice,
    AnswerScore,
    AnswerText,
    ColumnMapping,
    QuestionNode,
    QuestionOption,
    Response,
    ResponseNodeState,
)
from nps_platform.models.raw import ExcelColumn
from nps_platform.schemas.workbench import RawAnswerPage, RawAnswerRow


class RawAnswerService:
    def __init__(self, database_url: str):
        self.session_factory = make_session_factory(database_url)

    def list_answers(
        self,
        period_key: str,
        question_id: str | None = None,
        limit: int = 100,
        offset: int = 0,
        include_audit: bool = False,
    ) -> RawAnswerPage:
        limit = max(1, min(limit, 500))
        offset = max(0, offset)
        with self.session_factory() as session:
            month_expr = self._month_expr()
            period_survey_version_ids = list(
                session.scalars(
                    select(Response.survey_version_id)
                    .where(month_expr == period_key)
                    .distinct()
                    .order_by(Response.survey_version_id)
                )
            )
            if not period_survey_version_ids:
                return RawAnswerPage(
                    period_key=period_key,
                    total=0,
                    limit=limit,
                    offset=offset,
                    rows=[],
                )

            node_statement = (
                select(QuestionNode)
                .where(QuestionNode.survey_version_id.in_(period_survey_version_ids))
                .order_by(QuestionNode.survey_version_id, QuestionNode.ordinal)
            )
            if question_id is not None:
                node_statement = node_statement.where(QuestionNode.id == question_id)
            nodes = list(session.scalars(node_statement))
            eligible_survey_version_ids = (
                sorted({node.survey_version_id for node in nodes})
                if question_id is not None
                else period_survey_version_ids
            )
            if not eligible_survey_version_ids:
                return RawAnswerPage(
                    period_key=period_key,
                    total=0,
                    limit=limit,
                    offset=offset,
                    rows=[],
                )

            period_response_statement = select(Response).where(
                month_expr == period_key,
                Response.survey_version_id.in_(eligible_survey_version_ids),
            )
            total = session.scalar(
                select(func.count(Response.id)).where(
                    month_expr == period_key,
                    Response.survey_version_id.in_(eligible_survey_version_ids),
                )
            )
            if total is None:
                total = 0
            responses = list(
                session.scalars(
                    period_response_statement.order_by(Response.id).limit(limit).offset(offset)
                )
            )
            if not responses:
                return RawAnswerPage(
                    period_key=period_key,
                    total=total,
                    limit=limit,
                    offset=offset,
                    rows=[],
                )

            response_ids = [response.id for response in responses]
            node_ids = [node.id for node in nodes]
            nodes_by_version: dict[str, list[QuestionNode]] = defaultdict(list)
            for node in nodes:
                nodes_by_version[node.survey_version_id].append(node)

            score_by_response_node = self._scores(session, response_ids, node_ids)
            text_by_response_node = self._texts(session, response_ids, node_ids)
            choices_by_response_node = self._choices(session, response_ids, node_ids)
            state_by_response_node = self._states(session, response_ids, node_ids)
            option_labels = self._option_labels(session, node_ids)
            audit_columns = self._audit_columns(session, node_ids) if include_audit else {}

            rows: list[RawAnswerRow] = []
            for response in responses:
                for node in nodes_by_version.get(response.survey_version_id, []):
                    key = (response.id, node.id)
                    node_state = state_by_response_node.get(key, "not_reached")
                    base = self._base_row(
                        response=response,
                        period_key=period_key,
                        node=node,
                        node_state=node_state,
                        excel_column_name=audit_columns.get(node.id) if include_audit else None,
                    )
                    if key in score_by_response_node:
                        rows.append(
                            base.model_copy(
                                update={
                                    "answer_kind": "score",
                                    "answer_value": score_by_response_node[key],
                                }
                            )
                        )
                    elif key in text_by_response_node:
                        text_value = text_by_response_node[key]
                        rows.append(
                            base.model_copy(
                                update={
                                    "answer_kind": "open_text",
                                    "answer_value": text_value,
                                    "text_value": text_value,
                                }
                            )
                        )
                    elif key in choices_by_response_node:
                        for option_value in choices_by_response_node[key]:
                            rows.append(
                                base.model_copy(
                                    update={
                                        "answer_kind": "choice",
                                        "answer_value": option_value,
                                        "option_label": option_labels.get(
                                            (node.id, option_value),
                                            option_value,
                                        ),
                                    }
                                )
                            )
                    else:
                        rows.append(base)

            return RawAnswerPage(
                period_key=period_key,
                total=total,
                limit=limit,
                offset=offset,
                rows=rows,
            )

    def _base_row(
        self,
        response: Response,
        period_key: str,
        node: QuestionNode,
        node_state: str,
        excel_column_name: str | None,
    ) -> RawAnswerRow:
        return RawAnswerRow(
            response_id=response.id,
            source_id=response.source_id,
            period_key=period_key,
            survey_version_id=response.survey_version_id,
            business_domain=node.business_domain or node.module,
            survey_path=list(node.survey_path_json or [node.display_name]),
            question_id=node.id,
            question_text=node.display_name,
            answer_kind="state",
            node_state=node_state,
            excel_row_index=None,
            excel_column_name=excel_column_name,
        )

    def _scores(
        self,
        session,
        response_ids: list[str],
        node_ids: list[str],
    ) -> dict[tuple[str, str], float]:
        if not node_ids:
            return {}
        rows = session.execute(
            select(AnswerScore.response_id, AnswerScore.question_node_id, AnswerScore.score_value)
            .where(
                AnswerScore.response_id.in_(response_ids),
                AnswerScore.question_node_id.in_(node_ids),
            )
        ).all()
        return {
            (response_id, question_node_id): score_value
            for response_id, question_node_id, score_value in rows
        }

    def _texts(
        self,
        session,
        response_ids: list[str],
        node_ids: list[str],
    ) -> dict[tuple[str, str], str]:
        if not node_ids:
            return {}
        rows = session.execute(
            select(AnswerText.response_id, AnswerText.question_node_id, AnswerText.text_value)
            .where(
                AnswerText.response_id.in_(response_ids),
                AnswerText.question_node_id.in_(node_ids),
            )
        ).all()
        return {
            (response_id, question_node_id): text_value
            for response_id, question_node_id, text_value in rows
        }

    def _choices(
        self,
        session,
        response_ids: list[str],
        node_ids: list[str],
    ) -> dict[tuple[str, str], list[str]]:
        if not node_ids:
            return {}
        rows = session.execute(
            select(
                AnswerChoice.response_id,
                AnswerChoice.question_node_id,
                AnswerChoice.option_value,
            )
            .where(
                AnswerChoice.response_id.in_(response_ids),
                AnswerChoice.question_node_id.in_(node_ids),
            )
            .order_by(
                AnswerChoice.response_id,
                AnswerChoice.question_node_id,
                AnswerChoice.option_value,
            )
        ).all()
        choices: dict[tuple[str, str], list[str]] = defaultdict(list)
        for response_id, question_node_id, option_value in rows:
            choices[(response_id, question_node_id)].append(option_value)
        return dict(choices)

    def _states(
        self,
        session,
        response_ids: list[str],
        node_ids: list[str],
    ) -> dict[tuple[str, str], str]:
        if not node_ids:
            return {}
        rows = session.execute(
            select(
                ResponseNodeState.response_id,
                ResponseNodeState.question_node_id,
                ResponseNodeState.state,
            )
            .where(
                ResponseNodeState.response_id.in_(response_ids),
                ResponseNodeState.question_node_id.in_(node_ids),
            )
        ).all()
        return {
            (response_id, question_node_id): state
            for response_id, question_node_id, state in rows
        }

    def _option_labels(self, session, node_ids: list[str]) -> dict[tuple[str, str], str]:
        if not node_ids:
            return {}
        rows = session.execute(
            select(
                QuestionOption.question_node_id,
                QuestionOption.option_value,
                QuestionOption.option_label,
            )
            .where(QuestionOption.question_node_id.in_(node_ids))
        ).all()
        return {
            (question_node_id, option_value): option_label
            for question_node_id, option_value, option_label in rows
        }

    def _audit_columns(self, session, node_ids: list[str]) -> dict[str, str]:
        if not node_ids:
            return {}
        rows = session.execute(
            select(ColumnMapping.question_node_id, ExcelColumn.column_name)
            .join(ExcelColumn, ColumnMapping.raw_column_id == ExcelColumn.id)
            .where(ColumnMapping.question_node_id.in_(node_ids))
        ).all()
        return {question_node_id: column_name for question_node_id, column_name in rows}

    @staticmethod
    def _month_expr():
        return Response.attributes_json.op("->>")(RESPONSE_MONTH_COLUMN)
