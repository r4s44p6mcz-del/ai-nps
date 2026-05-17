from __future__ import annotations

from typing import Any

from pydantic import BaseModel


class BusinessMonthSummary(BaseModel):
    period_key: str
    response_count: int


class BusinessGroupSummary(BaseModel):
    group_id: str
    group_code: str
    name: str
    group_kind: str
    business_domain: str
    parent_group_id: str | None = None
    parent_group_code: str | None = None
    group_path: list[str]
    depth: int
    ordinal: int
    reached_count: int = 0
    answered_count: int = 0


class BusinessFieldSummary(BaseModel):
    field_id: str
    field_code: str
    group_id: str
    field_collection: str
    field_role: str
    question_intent: str | None = None
    answer_type: str
    source_column_letter: str
    source_column_index: int
    source_column_name: str
    parser: dict[str, Any]
    ordinal: int


class BusinessResponseTrace(BaseModel):
    survey_dispatch_id: str
    source: dict[str, Any]
    attributes: dict[str, Any]
    group_states: list[dict[str, Any]]
    field_states: list[dict[str, Any]]
    answers: list[dict[str, Any]]
