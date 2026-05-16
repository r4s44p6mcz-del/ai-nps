from __future__ import annotations

from typing import Any

from pydantic import BaseModel


class ScopeSummary(BaseModel):
    scope_id: str
    period_key: str
    sheet_name: str
    survey_version_id: str
    response_count: int
    module_count: int
    question_count: int
    data_quality_warnings: list[str]


class ModuleSummary(BaseModel):
    module_key: str
    display_name: str
    question_count: int


class QuestionSummary(BaseModel):
    question_id: str
    display_name: str
    source_column: str
    module: str
    question_type: str
    has_score: bool
    has_choice: bool
    has_text: bool
    reached_count: int
    answered_count: int


class SurveyEdgeSummary(BaseModel):
    source_question_id: str
    target_question_id: str
    label: str
    condition: dict[str, Any]


class SurveyTreeResponse(BaseModel):
    scope: ScopeSummary
    nodes: list[QuestionSummary]
    edges: list[SurveyEdgeSummary]


class AnalysisTool(BaseModel):
    tool_key: str
    display_name: str
    available: bool
    reason: str


class ChoiceSummary(BaseModel):
    value: str
    count: int
    rate: float | None = None


class TextSummary(BaseModel):
    count: int
    samples: list[str]


class AnswerBundleResponse(BaseModel):
    scope: ScopeSummary
    question: QuestionSummary
    upstream_path: list[SurveyEdgeSummary]
    downstream_questions: list[QuestionSummary]
    score_summary: dict[str, Any]
    choice_summary: list[ChoiceSummary]
    text_summary: TextSummary
    node_state: dict[str, int]
    available_tools: list[AnalysisTool]


class HarnessTraceResponse(BaseModel):
    run_id: str | None = None
    task_id: str | None = None
    tool_key: str
    model_provider: str | None = None
    model_name: str | None = None
    prompt_template: str | None = None
    input_scope: dict[str, Any]
    transparent_fields: list[str]
    can_rerun: bool


class EvidenceSetResponse(BaseModel):
    scope: ScopeSummary
    subject_key: str
    evidence: list[dict[str, Any]]
    issue_candidates: list[dict[str, Any]]
