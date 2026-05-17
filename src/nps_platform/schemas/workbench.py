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


class ModelRunSummary(BaseModel):
    run_id: str
    node_key: str
    status: str
    payload: dict[str, Any]


class HarnessTraceDetail(BaseModel):
    run_id: str | None = None
    task_id: str | None = None
    raw_output_id: str | None = None
    raw_output_count: int = 0
    raw_output_selection_policy: str = "latest_created_at"
    tool_key: str
    model_provider: str | None = None
    model_name: str | None = None
    prompt_template: str | None = None
    input_scope: dict[str, Any]
    raw_input: dict[str, Any] | None = None
    raw_output: dict[str, Any] | None = None
    parsed_output: dict[str, Any] | None = None
    transparent_fields: list[str]
    can_rerun: bool


class EvidenceSetResponse(BaseModel):
    scope: ScopeSummary
    subject_key: str
    evidence: list[dict[str, Any]]
    issue_candidates: list[dict[str, Any]]


class AnalysisAvailability(BaseModel):
    available: bool
    reason: str | None = None


class DriverResultSummary(BaseModel):
    available: bool
    reason: str | None = None
    target_question_id: str | None = None
    target_display_name: str | None = None
    feature_count: int = 0
    result: dict[str, Any] | None = None


class SemanticSummary(BaseModel):
    available: bool
    reason: str | None = None
    unit: dict[str, Any] | None = None
    llm_task_id: str | None = None
    item_count: int = 0
    text_count: int = 0
    parsed_item_count: int = 0
    matched_task_period_key: str | None = None
    themes: list[dict[str, Any]]


class HarnessLink(BaseModel):
    available: bool
    reason: str | None = None
    llm_task_id: str | None = None
    transparent_fields: list[str]
    context: dict[str, Any]


class SemanticRunRequest(BaseModel):
    dry_run: bool = False
    max_samples: int = 80
    provider: str | None = None
    model_name: str | None = None


class SemanticRunResponse(BaseModel):
    task_id: str
    run_id: str
    raw_output_id: str | None = None
    period_key: str
    analysis_object_id: str
    semantic_question_id: str
    semantic_question_name: str
    status: str
    dry_run: bool
    text_count: int
    input_sample_count: int
    parsed_item_count: int
    provider: str
    model_name: str
    harness_trace_url: str
    warnings: list[str]


class MonthSummary(BaseModel):
    period_key: str
    response_count: int
    survey_version_ids: list[str]
    question_count: int
    data_quality_warnings: list[str]


class AnalysisObjectSummary(BaseModel):
    object_id: str
    question_id: str
    display_name: str
    analysis_level: str
    parent_object_id: str | None = None
    comparable_group: str
    business_domain: str
    survey_path: list[str]
    has_score: bool
    has_choice: bool
    has_text: bool
    reached_count: int
    answered_count: int


class AnalysisObjectDetailResponse(BaseModel):
    period_key: str
    object: AnalysisObjectSummary
    answer_bundle: AnswerBundleResponse
    driver_result: DriverResultSummary
    semantic_summary: SemanticSummary
    evidence_set: EvidenceSetResponse
    harness: HarnessLink


class StructureGap(BaseModel):
    gap_key: str
    period_key: str
    question_id: str | None = None
    display_name: str
    analysis_level: str | None = None
    business_domain: str | None = None
    gap_type: str
    severity: str
    summary: str
    suggested_action: str
    evidence: dict[str, Any]


class RelatedAnalysisObjectsResponse(BaseModel):
    period_key: str
    selected_object_id: str
    direct_children: list[AnalysisObjectSummary]
    related_objects: list[AnalysisObjectSummary]
    structure_gaps: list[StructureGap]


class MetricSnapshot(BaseModel):
    object_id: str
    display_name: str
    analysis_level: str
    comparable_group: str
    metric: dict[str, Any]


class MonthDashboardResponse(BaseModel):
    period_key: str
    response_count: int
    overall: MetricSnapshot | None
    board_metrics: list[MetricSnapshot]
    data_quality_warnings: list[str]


class SurveyOriginalQuestion(BaseModel):
    question_id: str
    display_name: str
    question_type: str
    options: list[str]
    survey_path: list[str]
    reached_count: int


class SurveyOriginalSection(BaseModel):
    section_key: str
    display_name: str
    questions: list[SurveyOriginalQuestion]


class SurveyGraphNode(BaseModel):
    id: str
    label: str
    analysis_level: str
    business_domain: str


class SurveyGraphEdge(BaseModel):
    source: str
    target: str
    label: str
    condition: dict[str, Any]


class SurveyGraph(BaseModel):
    nodes: list[SurveyGraphNode]
    edges: list[SurveyGraphEdge]


class SurveyChangeRecord(BaseModel):
    change_type: str
    source_question_id: str | None = None
    target_question_id: str | None = None
    summary: str
    confidence: float


class SurveyContextResponse(BaseModel):
    period_key: str
    original_sections: list[SurveyOriginalSection]
    graph: SurveyGraph
    change_history: list[SurveyChangeRecord]


class RawAnswerRow(BaseModel):
    response_id: str
    source_id: str | None = None
    period_key: str
    survey_version_id: str
    business_domain: str
    survey_path: list[str]
    question_id: str
    question_text: str
    answer_kind: str
    answer_value: str | float | None = None
    option_label: str | None = None
    text_value: str | None = None
    node_state: str
    excel_row_index: int | None = None
    excel_column_name: str | None = None


class RawAnswerPage(BaseModel):
    period_key: str
    total: int
    limit: int
    offset: int
    rows: list[RawAnswerRow]


class DataObjectField(BaseModel):
    name: str
    type: str
    description: str
    source: str
    nullable: bool = True


class DataObjectSummary(BaseModel):
    key: str
    title: str
    schema_group: str
    mission: str
    grain: str
    default_sort: list[str]


class DataObjectDetail(DataObjectSummary):
    logic: str
    source_tables: list[str]
    fields: list[DataObjectField]
    warnings: list[str]
    sample_prompts: list[str]


class DataObjectRowsPage(BaseModel):
    period_key: str
    object_key: str
    total: int
    limit: int
    offset: int
    rows: list[dict[str, Any]]


class SqlCopilotRequest(BaseModel):
    object_key: str
    user_prompt: str
    scenario_key: str | None = None


class SqlSafetyCheck(BaseModel):
    allowed: bool
    reasons: list[str]
    normalized_sql: str


class SqlCopilotResponse(BaseModel):
    period_key: str
    object_key: str
    scenario_key: str | None
    generated_sql: str
    explanation: str
    used_objects: list[str]
    filters: list[str]
    warnings: list[str]
    safety: SqlSafetyCheck
