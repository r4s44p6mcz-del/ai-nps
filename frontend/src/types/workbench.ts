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
