import type {
  AnswerBundleResponse,
  EvidenceSetResponse,
  ModuleSummary,
  QuestionSummary,
  ScopeSummary,
  SurveyTreeResponse,
} from "./types/workbench";

const API_BASE = "http://127.0.0.1:8000";

export type SurveyPath = {
  nodes: Array<{ id: string; label: string }>;
  edges: Array<{ source: string; target: string; label: string }>;
};

export type EnduranceAnalysis = {
  period_key: string;
  subject: string;
  metrics: {
    n?: number;
    mean?: number;
    low_rate_0_8?: number;
    nps_like?: number;
    [key: string]: unknown;
  };
  llm: Record<string, unknown>;
  evidence_matrix: EvidenceItem[];
  issue_card: IssueCard;
};

export type EvidenceItem = {
  evidence_type?: string;
  support_status?: string;
  summary?: string;
  payload?: unknown;
};

export type IssueCard = {
  title?: string;
  "所属模块"?: string;
  "问题定义"?: string;
  "影响人群"?: string;
  "影响范围"?: string;
  "可能机制"?: string;
  "建议动作"?: string[];
  "验证指标"?: string[];
  "风险/置信度"?: string;
  "样例原声"?: string[];
};

export type HarnessInfo = {
  llm_unit: string;
  default_provider: string;
  model_name: string;
  base_url?: string | null;
  api_key_configured: boolean;
  max_concurrency: number;
  batch_size: number;
  transparent_fields: string[];
};

async function fetchJson<T>(path: string, errorMessage: string): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`);
  if (!response.ok) throw new Error(errorMessage);
  return response.json() as Promise<T>;
}

export function fetchSurveyPath() {
  return fetchJson<SurveyPath>("/survey/demo/path", "Failed to fetch survey path");
}

export function fetchEnduranceAnalysis() {
  return fetchJson<EnduranceAnalysis>(
    "/analysis/demo/endurance",
    "Failed to fetch endurance analysis",
  );
}

export function fetchHarnessInfo() {
  return fetchJson<HarnessInfo>("/ai/demo/harness", "Failed to fetch harness info");
}

export function fetchScopes() {
  return fetchJson<ScopeSummary[]>("/api/scopes", "Failed to fetch scopes");
}

export function fetchScopeSummary(scopeId: string) {
  return fetchJson<ScopeSummary>(
    `/api/scopes/${encodeURIComponent(scopeId)}/summary`,
    "Failed to fetch scope summary",
  );
}

export function fetchModules(scopeId: string) {
  return fetchJson<ModuleSummary[]>(
    `/api/scopes/${encodeURIComponent(scopeId)}/modules`,
    "Failed to fetch modules",
  );
}

export function fetchQuestions(scopeId: string, moduleKey: string) {
  return fetchJson<QuestionSummary[]>(
    `/api/scopes/${encodeURIComponent(scopeId)}/modules/${encodeURIComponent(moduleKey)}/questions`,
    "Failed to fetch questions",
  );
}

export function fetchSurveyTree(scopeId: string) {
  return fetchJson<SurveyTreeResponse>(
    `/api/scopes/${encodeURIComponent(scopeId)}/survey-tree`,
    "Failed to fetch survey tree",
  );
}

export function fetchAnswerBundle(scopeId: string, questionId: string) {
  return fetchJson<AnswerBundleResponse>(
    `/api/scopes/${encodeURIComponent(scopeId)}/questions/${encodeURIComponent(questionId)}/bundle`,
    "Failed to fetch answer bundle",
  );
}

export function fetchEvidenceSet(scopeId: string) {
  return fetchJson<EvidenceSetResponse>(
    `/api/scopes/${encodeURIComponent(scopeId)}/evidence`,
    "Failed to fetch evidence set",
  );
}
