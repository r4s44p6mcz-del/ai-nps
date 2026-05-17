import type { AnalysisObjectDetailResponse, SemanticRunRequest } from "../types/workbench";

type AnalysisObjectDetailPanelProps = {
  detail: AnalysisObjectDetailResponse | null;
  loading: boolean;
  error: string | null;
  semanticRunning: boolean;
  semanticRunError: string | null;
  semanticRunRequest: SemanticRunRequest;
  onOpenHarness: () => void;
  onSemanticRunRequestChange: (patch: Partial<SemanticRunRequest>) => void;
  onRunSemantic: () => void;
};

const SCORE_LABELS: Record<string, string> = {
  n: "样本数",
  mean: "均值",
  promoter_count: "推荐者",
  passive_count: "中立者",
  detractor_count: "贬损者",
  nps_like: "NPS 化指标",
  low_rate_0_8: "0-8 分占比",
};

export function AnalysisObjectDetailPanel({
  detail,
  loading,
  error,
  semanticRunning,
  semanticRunError,
  semanticRunRequest,
  onOpenHarness,
  onSemanticRunRequestChange,
  onRunSemantic,
}: AnalysisObjectDetailPanelProps) {
  if (!detail && !loading && !error) {
    return (
      <div className="panel analysis-detail-panel">
        <div className="panel-head">
          <div>
            <p className="eyebrow">Object Detail</p>
            <h2>分析对象详情</h2>
          </div>
          <span>评分 / 选项 / 主观文本 / 模型</span>
        </div>
        <div className="empty-state analysis-detail-empty">
          <strong>选择一个下级对象</strong>
          <span>从上方层级表点击具体问题或小模块后，在这里展开答案束、驱动诊断、语义聚类和证据链。</span>
        </div>
      </div>
    );
  }

  return (
    <div className="panel analysis-detail-panel">
      <div className="panel-head">
        <div>
          <p className="eyebrow">Object Detail</p>
          <h2>{detail?.object.display_name ?? "分析对象详情"}</h2>
        </div>
        <span>{detail ? `${detail.period_key} / ${detail.object.analysis_level}` : "加载中"}</span>
      </div>

      {loading ? <div className="analysis-status">正在生成对象详情...</div> : null}
      {error ? <div className="analysis-status analysis-status--error">{error}</div> : null}
      {semanticRunning ? <div className="analysis-status">正在运行语义分析...</div> : null}
      {semanticRunError ? (
        <div className="analysis-status analysis-status--error">{semanticRunError}</div>
      ) : null}

      {detail ? (
        <div className="analysis-detail-body">
          <section className="analysis-detail-section">
            <div className="analysis-detail-title">
              <div>
                <h3>答案束</h3>
                <p>当前对象在本月问卷中的评分、选项和主观文本，作为后续模型分析的输入边界。</p>
              </div>
              <div className="analysis-detail-actions">
                <button className="nps-secondary-button" type="button" onClick={onOpenHarness}>
                  查看 Harness
                </button>
              </div>
            </div>

            <div className="analysis-detail-meta">
              <span>{detail.object.business_domain}</span>
              <span>{detail.object.comparable_group}</span>
              <span>{detail.object.survey_path.join(" / ") || detail.object.display_name}</span>
            </div>

            <div className="analysis-metric-row">
              {scoreEntries(detail.answer_bundle.score_summary).map(([key, value]) => (
                <div key={key}>
                  <span>{SCORE_LABELS[key] ?? key}</span>
                  <strong>{formatScoreMetric(key, value)}</strong>
                </div>
              ))}
            </div>

            <div className="analysis-detail-subgrid">
              <div>
                <h4>选项分布</h4>
                <div className="analysis-detail-list">
                  {detail.answer_bundle.choice_summary.slice(0, 6).map((choice) => (
                    <div key={choice.value}>
                      <span>{choice.value}</span>
                      <strong>
                        {formatInteger(choice.count)}
                        <small>{formatPercent(choice.rate)}</small>
                      </strong>
                    </div>
                  ))}
                  {!detail.answer_bundle.choice_summary.length ? <p>无结构化选项。</p> : null}
                </div>
              </div>
              <div>
                <h4>主观答文本</h4>
                <div className="analysis-quote-list">
                  <span>{formatInteger(detail.answer_bundle.text_summary.count)} 条文本</span>
                  {detail.answer_bundle.text_summary.samples.slice(0, 3).map((sample, index) => (
                    <blockquote key={`${index}-${sample}`}>{sample}</blockquote>
                  ))}
                  {!detail.answer_bundle.text_summary.count ? <p>该节点没有直接主观文本。</p> : null}
                </div>
              </div>
            </div>
          </section>

          <section className="analysis-detail-section">
            <div className="analysis-detail-title">
              <div>
                <h3>驱动诊断</h3>
                <p>按当前对象的上级目标评分和同级评分对象运行相关性、岭回归和稳定性诊断。</p>
              </div>
              <StatusPill available={detail.driver_result.available} />
            </div>
            <dl className="analysis-detail-kv">
              <dt>目标评分</dt>
              <dd>{detail.driver_result.target_display_name ?? "-"}</dd>
              <dt>特征数量</dt>
              <dd>{formatInteger(detail.driver_result.feature_count)}</dd>
              <dt>可用样本</dt>
              <dd>{formatInteger(recordNumber(detail.driver_result.result, "n"))}</dd>
              <dt>说明</dt>
              <dd>{detail.driver_result.reason ?? "可用于解释同层对象对上级评分的相对贡献。"}</dd>
            </dl>
            <RankedList
              title="Top 驱动因子"
              rows={coefficientRows(detail.driver_result.result)}
              emptyText="当前没有可展示的模型系数。"
            />
          </section>

          <section className="analysis-detail-section">
            <div className="analysis-detail-title">
              <div>
                <h3>LLM 语义聚类</h3>
                <p>遵循单月、单主观题的渐进暴露原则，保留调用单元、任务和聚类结果之间的透明连接。</p>
              </div>
              <div className="analysis-detail-actions">
                <button
                  className="nps-secondary-button"
                  type="button"
                  disabled={semanticRunning || !detail.semantic_summary.unit}
                  onClick={onRunSemantic}
                >
                  {detail.semantic_summary.llm_task_id ? "重跑语义分析" : "运行语义分析"}
                </button>
                <StatusPill available={detail.semantic_summary.available} />
              </div>
            </div>
            <div className="semantic-run-controls" aria-label="语义运行配置">
              <label>
                <span>Provider</span>
                <select
                  value={semanticRunRequest.provider ?? ""}
                  onChange={(event) =>
                    onSemanticRunRequestChange({ provider: event.target.value || null })
                  }
                >
                  <option value="">环境默认</option>
                  <option value="deepseek">DeepSeek</option>
                  <option value="fake">规则演示</option>
                </select>
              </label>
              <label>
                <span>样本量</span>
                <input
                  max={500}
                  min={1}
                  type="number"
                  value={semanticRunRequest.max_samples ?? 80}
                  onChange={(event) =>
                    onSemanticRunRequestChange({
                      max_samples: clampSampleSize(Number(event.target.value)),
                    })
                  }
                />
              </label>
              <label className="semantic-run-check">
                <input
                  checked={Boolean(semanticRunRequest.dry_run)}
                  type="checkbox"
                  onChange={(event) =>
                    onSemanticRunRequestChange({ dry_run: event.target.checked })
                  }
                />
                <span>只生成 Harness 任务</span>
              </label>
            </div>
            <dl className="analysis-detail-kv">
              <dt>语义题目</dt>
              <dd>{String(detail.semantic_summary.unit?.question_name ?? "-")}</dd>
              <dt>调用单元</dt>
              <dd>{String(detail.semantic_summary.unit?.unit_key ?? "-")}</dd>
              <dt>Task ID</dt>
              <dd>{detail.semantic_summary.llm_task_id ?? "-"}</dd>
              <dt>任务范围</dt>
              <dd>{detail.semantic_summary.matched_task_period_key ?? "-"}</dd>
              <dt>当前文本量</dt>
              <dd>{formatInteger(detail.semantic_summary.text_count)}</dd>
              <dt>解析输出量</dt>
              <dd>{formatInteger(detail.semantic_summary.parsed_item_count)}</dd>
              <dt>说明</dt>
              <dd>{detail.semantic_summary.reason ?? "已匹配可复用的 LLM 聚类结果。"}</dd>
            </dl>
            <ThemeList themes={detail.semantic_summary.themes} />
          </section>

          <section className="analysis-detail-section">
            <div className="analysis-detail-title">
              <div>
                <h3>证据与问题候选</h3>
                <p>把指标、驱动和语义结果整理为可审计证据，支撑后续问题拆解和行动建议生成。</p>
              </div>
              <span className="analysis-count-pill">
                {formatInteger(
                  detail.evidence_set.evidence.length + detail.evidence_set.issue_candidates.length,
                )}{" "}
                条记录
              </span>
            </div>
            <EvidencePreview detail={detail} />
          </section>
        </div>
      ) : null}
    </div>
  );
}

function StatusPill({ available }: { available: boolean }) {
  return (
    <span className={available ? "analysis-status-pill" : "analysis-status-pill is-pending"}>
      {available ? "可用" : "待完善"}
    </span>
  );
}

function RankedList({
  title,
  rows,
  emptyText,
}: {
  title: string;
  rows: Array<{ label: string; value: string }>;
  emptyText: string;
}) {
  return (
    <div className="analysis-ranked-list">
      <h4>{title}</h4>
      {rows.length ? (
        rows.map((row) => (
          <div key={row.label}>
            <span>{row.label}</span>
            <strong>{row.value}</strong>
          </div>
        ))
      ) : (
        <p>{emptyText}</p>
      )}
    </div>
  );
}

function ThemeList({ themes }: { themes: Array<Record<string, unknown>> }) {
  if (!themes.length) {
    return <p className="analysis-muted">当前对象暂未形成可展示的主题聚类。</p>;
  }

  return (
    <div className="analysis-theme-list">
      {themes.slice(0, 6).map((theme, index) => (
        <article key={`${String(theme.theme)}-${String(theme.subtheme)}-${index}`}>
          <div>
            <strong>{String(theme.theme ?? "未归类")}</strong>
            <span>{String(theme.subtheme ?? "")}</span>
          </div>
          <small>
            {formatInteger(asNumber(theme.count))} 条 / {String(theme.severity ?? "severity -")}
          </small>
          {theme.evidence_text ? <p>{String(theme.evidence_text)}</p> : null}
        </article>
      ))}
    </div>
  );
}

function EvidencePreview({ detail }: { detail: AnalysisObjectDetailResponse }) {
  const evidenceRows = detail.evidence_set.evidence.slice(-4).reverse();
  const issueRows = detail.evidence_set.issue_candidates.slice(-3).reverse();

  return (
    <div className="analysis-evidence-preview">
      <div>
        <h4>证据</h4>
        {evidenceRows.map((item, index) => (
          <article key={`evidence-${index}`}>
            <strong>{stringValue(item.evidence_type, "evidence")}</strong>
            <span>{stringValue(item.support_status, "unknown")}</span>
            <p>{stringValue(item.summary, "-")}</p>
          </article>
        ))}
        {!evidenceRows.length ? <p>暂无证据记录。</p> : null}
      </div>
      <div>
        <h4>候选问题</h4>
        {issueRows.map((item, index) => (
          <article key={`issue-${index}`}>
            <strong>{stringValue(item.title, "候选问题")}</strong>
            <p>{stringValue(item.problem_definition ?? item["问题定义"], "-")}</p>
          </article>
        ))}
        {!issueRows.length ? <p>暂无候选问题。</p> : null}
      </div>
    </div>
  );
}

function scoreEntries(scoreSummary: Record<string, unknown>) {
  const preferred = ["n", "mean", "nps_like", "low_rate_0_8", "promoter_count", "passive_count", "detractor_count"];
  return preferred
    .map((key) => [key, scoreSummary[key]] as const)
    .filter(([, value]) => value !== null && value !== undefined);
}

function coefficientRows(result?: Record<string, unknown> | null) {
  const model = asRecord(result?.model);
  const coefficients = asRecordArray(model?.coefficients);
  if (coefficients.length) {
    return coefficients.slice(0, 5).map((item) => ({
      label: String(item.feature ?? "-"),
      value: formatSignedNumber(asNumber(item.coefficient)),
    }));
  }

  const correlations = asRecordArray(result?.correlations);
  return correlations.slice(0, 5).map((item) => ({
    label: String(item.feature ?? "-"),
    value: formatSignedNumber(asNumber(item.spearman ?? item.pearson)),
  }));
}

function asRecord(value: unknown) {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : null;
}

function asRecordArray(value: unknown) {
  return Array.isArray(value)
    ? value.filter((item): item is Record<string, unknown> => Boolean(asRecord(item)))
    : [];
}

function recordNumber(record: Record<string, unknown> | null | undefined, key: string) {
  return asNumber(record?.[key]);
}

function clampSampleSize(value: number) {
  if (!Number.isFinite(value)) return 80;
  return Math.min(500, Math.max(1, Math.round(value)));
}

function asNumber(value: unknown) {
  return typeof value === "number" && Number.isFinite(value) ? value : null;
}

function formatScoreMetric(key: string, value: unknown) {
  if (key === "nps_like" || key === "low_rate_0_8") return formatPercent(asNumber(value));
  if (key === "mean") return formatDecimal(asNumber(value));
  return formatInteger(asNumber(value));
}

function formatInteger(value: unknown) {
  const numberValue = asNumber(value);
  return numberValue === null ? "-" : new Intl.NumberFormat("zh-CN").format(numberValue);
}

function formatDecimal(value: number | null) {
  return value === null
    ? "-"
    : value.toLocaleString("zh-CN", { maximumFractionDigits: 2, minimumFractionDigits: 2 });
}

function formatPercent(value?: number | null) {
  return typeof value === "number" && Number.isFinite(value) ? `${(value * 100).toFixed(1)}%` : "-";
}

function formatSignedNumber(value: number | null) {
  if (value === null) return "-";
  return value.toLocaleString("zh-CN", {
    maximumFractionDigits: 3,
    minimumFractionDigits: 3,
    signDisplay: "exceptZero",
  });
}

function stringValue(value: unknown, fallback: string) {
  if (value === null || value === undefined || value === "") return fallback;
  if (Array.isArray(value)) return value.join("、");
  if (typeof value === "object") return JSON.stringify(value);
  return String(value);
}
