from __future__ import annotations

from typing import Any

from pydantic import BaseModel


class BusinessMonthSummary(BaseModel):
    period_key: str
    response_count: int


class BusinessFilterOption(BaseModel):
    value: str
    count: int


class BusinessFilterSection(BaseModel):
    key: str
    label: str
    options: list[BusinessFilterOption]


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


class BusinessNpsMetric(BaseModel):
    month: str
    sample_count: int = 0
    promoter_count: int = 0
    passive_count: int = 0
    detractor_count: int = 0
    promoter_rate: float = 0
    passive_rate: float = 0
    detractor_rate: float = 0
    nps: int | None = None
    mean_score: float | None = None


class BusinessChildNpsRow(BaseModel):
    group_id: str
    group_code: str
    name: str
    group_kind: str
    business_domain: str
    months: list[BusinessNpsMetric]


class BusinessGroupNpsSummary(BaseModel):
    group_id: str
    group_code: str
    name: str
    selected_month: str
    current: BusinessNpsMetric
    trend: list[BusinessNpsMetric]
    children: list[BusinessChildNpsRow]


class BusinessNpsCatalog(BaseModel):
    selected_month: str
    months: list[str]
    groups: list[BusinessGroupNpsSummary]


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
