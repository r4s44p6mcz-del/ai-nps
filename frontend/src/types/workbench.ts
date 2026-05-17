export type ScopeSummary = {
  scope_id: string;
  period_key: string;
  sheet_name: string;
  survey_version_id: string;
  response_count: number;
  module_count: number;
  question_count: number;
  data_quality_warnings: string[];
};

export type ModuleSummary = {
  module_key: string;
  display_name: string;
  question_count: number;
};

export type QuestionSummary = {
  question_id: string;
  display_name: string;
  source_column: string;
  module: string;
  question_type: string;
  has_score: boolean;
  has_choice: boolean;
  has_text: boolean;
  reached_count: number;
  answered_count: number;
};

export type SurveyEdgeSummary = {
  source_question_id: string;
  target_question_id: string;
  label: string;
  condition: Record<string, unknown>;
};

export type SurveyTreeResponse = {
  scope: ScopeSummary;
  nodes: QuestionSummary[];
  edges: SurveyEdgeSummary[];
};

export type AnalysisTool = {
  tool_key: string;
  display_name: string;
  available: boolean;
  reason: string;
};

export type ChoiceSummary = {
  value: string;
  count: number;
  rate?: number | null;
};

export type TextSummary = {
  count: number;
  samples: string[];
};

export type AnswerBundleResponse = {
  scope: ScopeSummary;
  question: QuestionSummary;
  upstream_path: SurveyEdgeSummary[];
  downstream_questions: QuestionSummary[];
  score_summary: Record<string, unknown>;
  choice_summary: ChoiceSummary[];
  text_summary: TextSummary;
  node_state: Record<string, number>;
  available_tools: AnalysisTool[];
};

export type EvidenceSetResponse = {
  scope: ScopeSummary;
  subject_key: string;
  evidence: Array<Record<string, unknown>>;
  issue_candidates: Array<Record<string, unknown>>;
};

export type DriverResultSummary = {
  available: boolean;
  reason?: string | null;
  target_question_id?: string | null;
  target_display_name?: string | null;
  feature_count: number;
  result?: Record<string, unknown> | null;
};

export type SemanticSummary = {
  available: boolean;
  reason?: string | null;
  unit?: Record<string, unknown> | null;
  llm_task_id?: string | null;
  item_count: number;
  text_count: number;
  parsed_item_count: number;
  matched_task_period_key?: string | null;
  themes: Array<Record<string, unknown>>;
};

export type HarnessLink = {
  available: boolean;
  reason?: string | null;
  llm_task_id?: string | null;
  transparent_fields: string[];
  context: Record<string, unknown>;
};

export type SemanticRunRequest = {
  dry_run?: boolean;
  max_samples?: number;
  provider?: string | null;
  model_name?: string | null;
};

export type SemanticRunResponse = {
  task_id: string;
  run_id: string;
  raw_output_id?: string | null;
  period_key: string;
  analysis_object_id: string;
  semantic_question_id: string;
  semantic_question_name: string;
  status: string;
  dry_run: boolean;
  text_count: number;
  input_sample_count: number;
  parsed_item_count: number;
  provider: string;
  model_name: string;
  harness_trace_url: string;
  warnings: string[];
};

export type MonthSummary = {
  period_key: string;
  response_count: number;
  survey_version_ids: string[];
  question_count: number;
  data_quality_warnings: string[];
};

export type AnalysisObjectSummary = {
  object_id: string;
  question_id: string;
  display_name: string;
  analysis_level: string;
  parent_object_id?: string | null;
  comparable_group: string;
  business_domain: string;
  survey_path: string[];
  has_score: boolean;
  has_choice: boolean;
  has_text: boolean;
  reached_count: number;
  answered_count: number;
};

export type AnalysisObjectDetailResponse = {
  period_key: string;
  object: AnalysisObjectSummary;
  answer_bundle: AnswerBundleResponse;
  driver_result: DriverResultSummary;
  semantic_summary: SemanticSummary;
  evidence_set: EvidenceSetResponse;
  harness: HarnessLink;
};

export type StructureGap = {
  gap_key: string;
  period_key: string;
  question_id?: string | null;
  display_name: string;
  analysis_level?: string | null;
  business_domain?: string | null;
  gap_type: string;
  severity: string;
  summary: string;
  suggested_action: string;
  evidence: Record<string, unknown>;
};

export type RelatedAnalysisObjectsResponse = {
  period_key: string;
  selected_object_id: string;
  direct_children: AnalysisObjectSummary[];
  related_objects: AnalysisObjectSummary[];
  structure_gaps: StructureGap[];
};

export type MetricSnapshot = {
  object_id: string;
  display_name: string;
  analysis_level: string;
  comparable_group: string;
  metric: {
    n: number;
    mean?: number | null;
    promoter_count?: number;
    passive_count?: number;
    detractor_count?: number;
    nps_like?: number | null;
    low_rate_0_8?: number | null;
    [key: string]: unknown;
  };
};

export type MonthDashboardResponse = {
  period_key: string;
  response_count: number;
  overall: MetricSnapshot | null;
  board_metrics: MetricSnapshot[];
  data_quality_warnings: string[];
};

export type SurveyContextResponse = {
  period_key: string;
  original_sections: Array<{
    section_key: string;
    display_name: string;
    questions: Array<{
      question_id: string;
      display_name: string;
      question_type: string;
      options: string[];
      survey_path: string[];
      reached_count: number;
    }>;
  }>;
  graph: {
    nodes: Array<{ id: string; label: string; analysis_level: string; business_domain: string }>;
    edges: Array<{
      source: string;
      target: string;
      label: string;
      condition: Record<string, unknown>;
    }>;
  };
  change_history: Array<{
    change_type: string;
    source_question_id?: string | null;
    target_question_id?: string | null;
    summary: string;
    confidence: number;
  }>;
};

export type RawAnswerPage = {
  period_key: string;
  total: number;
  limit: number;
  offset: number;
  rows: Array<{
    response_id: string;
    source_id?: string | null;
    period_key: string;
    survey_version_id: string;
    business_domain: string;
    survey_path: string[];
    question_id: string;
    question_text: string;
    answer_kind: string;
    answer_value?: string | number | null;
    option_label?: string | null;
    text_value?: string | null;
    node_state: string;
    excel_row_index?: number | null;
    excel_column_name?: string | null;
  }>;
};

export type DataObjectField = {
  name: string;
  type: string;
  description: string;
  source: string;
  nullable: boolean;
};

export type DataObjectSummary = {
  key: string;
  title: string;
  schema_group: string;
  mission: string;
  grain: string;
  default_sort: string[];
};

export type DataObjectDetail = DataObjectSummary & {
  logic: string;
  source_tables: string[];
  fields: DataObjectField[];
  warnings: string[];
  sample_prompts: string[];
};

export type DataObjectRowsPage = {
  period_key: string;
  object_key: string;
  total: number;
  limit: number;
  offset: number;
  rows: Array<Record<string, unknown>>;
};

export type SqlCopilotRequest = {
  object_key: string;
  user_prompt: string;
  scenario_key?: string | null;
};

export type SqlCopilotResponse = {
  period_key: string;
  object_key: string;
  scenario_key?: string | null;
  generated_sql: string;
  explanation: string;
  used_objects: string[];
  filters: string[];
  warnings: string[];
  safety: {
    allowed: boolean;
    reasons: string[];
    normalized_sql: string;
  };
};

export type HarnessTraceDetail = {
  run_id?: string | null;
  task_id?: string | null;
  raw_output_id?: string | null;
  raw_output_count: number;
  raw_output_selection_policy: string;
  tool_key: string;
  model_provider?: string | null;
  model_name?: string | null;
  prompt_template?: string | null;
  input_scope: Record<string, unknown>;
  raw_input?: Record<string, unknown> | null;
  raw_output?: Record<string, unknown> | null;
  parsed_output?: Record<string, unknown> | null;
  transparent_fields: string[];
  can_rerun: boolean;
};
