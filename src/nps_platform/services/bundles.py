from __future__ import annotations

from sqlalchemy import func, select

from nps_platform.analysis.metrics import score_metrics
from nps_platform.models.core import (
    AnswerChoice,
    AnswerScore,
    AnswerText,
    QuestionNode,
    ResponseNodeState,
)
from nps_platform.schemas.workbench import ChoiceSummary, TextSummary


def _with_response_filter(statement, answer_model, response_id_select):
    if response_id_select is None:
        return statement
    return statement.where(answer_model.response_id.in_(response_id_select))


def score_summary(session, question_id: str, response_id_select=None) -> dict:
    statement = select(AnswerScore.score_value).where(AnswerScore.question_node_id == question_id)
    statement = _with_response_filter(statement, AnswerScore, response_id_select)
    values = session.scalars(statement).all()
    return score_metrics(values)


def choice_summary(session, question_id: str, response_id_select=None) -> list[ChoiceSummary]:
    statement = (
        select(AnswerChoice.option_value, func.count(AnswerChoice.id))
        .where(AnswerChoice.question_node_id == question_id)
        .group_by(AnswerChoice.option_value)
        .order_by(func.count(AnswerChoice.id).desc(), AnswerChoice.option_value)
    )
    statement = _with_response_filter(statement, AnswerChoice, response_id_select)
    rows = session.execute(statement).all()
    total = sum(count for _, count in rows)
    return [
        ChoiceSummary(
            value=value,
            count=count,
            rate=(count / total if total else None),
        )
        for value, count in rows
    ]


def text_summary(session, question_id: str, sample_size: int = 5, response_id_select=None) -> TextSummary:
    count_statement = select(func.count(AnswerText.id)).where(AnswerText.question_node_id == question_id)
    count_statement = _with_response_filter(count_statement, AnswerText, response_id_select)
    count = session.scalar(count_statement) or 0
    samples_statement = (
        select(AnswerText.text_value)
        .where(AnswerText.question_node_id == question_id)
        .limit(sample_size)
    )
    samples_statement = _with_response_filter(samples_statement, AnswerText, response_id_select)
    samples = session.scalars(samples_statement).all()
    return TextSummary(count=count, samples=samples)


def node_state_summary(session, question_id: str, response_id_select=None) -> dict[str, int]:
    statement = (
        select(ResponseNodeState.state, func.count(ResponseNodeState.id))
        .where(ResponseNodeState.question_node_id == question_id)
        .group_by(ResponseNodeState.state)
    )
    if response_id_select is not None:
        statement = statement.where(ResponseNodeState.response_id.in_(response_id_select))
    rows = session.execute(statement).all()
    result = {state: count for state, count in rows}
    answered = result.get("answered", 0)
    not_answered = result.get("not_answered", 0)
    return {
        "reached": answered + not_answered,
        "answered": answered,
        "not_answered": not_answered,
    }


def get_question_node(session, question_id: str) -> QuestionNode:
    node = session.get(QuestionNode, question_id)
    if node is None:
        raise ValueError(f"Unknown question_id: {question_id}")
    return node
