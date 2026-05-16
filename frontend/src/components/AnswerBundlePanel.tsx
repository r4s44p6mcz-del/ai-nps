import type { AnswerBundleResponse } from "../types/workbench";

function formatMetric(value: unknown) {
  if (typeof value === "number") {
    if (Number.isInteger(value)) return value.toLocaleString("zh-CN");
    return value.toLocaleString("zh-CN", { maximumFractionDigits: 2 });
  }
  if (value === null || value === undefined || value === "") return "-";
  return String(value);
}

function formatRate(value?: number | null) {
  if (typeof value !== "number") return "-";
  return `${(value * 100).toFixed(1)}%`;
}

function stateValue(nodeState: Record<string, number>, key: string, legacyKey: string) {
  return nodeState[key] ?? nodeState[legacyKey];
}

export function AnswerBundlePanel({ bundle }: { bundle?: AnswerBundleResponse }) {
  if (!bundle) {
    return (
      <section className="panel answerBundlePanel" id="answer-bundle">
        <div className="panelHeader">
          <div>
            <p className="eyebrow">Answer Bundle</p>
            <h2>评分 / 选项 / 主观答文本</h2>
          </div>
        </div>
        <p className="emptyText">选择一个问题后展示可用于分析的完整答案束。</p>
      </section>
    );
  }

  const scoreEntries = Object.entries(bundle.score_summary).filter(([, value]) => value !== null);

  return (
    <section className="panel answerBundlePanel" id="answer-bundle">
      <div className="panelHeader">
        <div>
          <p className="eyebrow">Answer Bundle</p>
          <h2>{bundle.question.display_name}</h2>
        </div>
        <span>{bundle.question.question_type}</span>
      </div>

      <div className="bundleStateGrid">
        <div>
          <strong>{formatMetric(stateValue(bundle.node_state, "reached", "reached_count"))}</strong>
          <span>触达</span>
        </div>
        <div>
          <strong>{formatMetric(stateValue(bundle.node_state, "answered", "answered_count"))}</strong>
          <span>回答</span>
        </div>
        <div>
          <strong>{formatMetric(stateValue(bundle.node_state, "not_answered", "unanswered_count"))}</strong>
          <span>未答</span>
        </div>
      </div>

      {scoreEntries.length > 0 ? (
        <>
          <h3>评分分布</h3>
          <div className="metricGrid compactMetrics">
            {scoreEntries.map(([key, value]) => (
              <div key={key}>
                <strong>{formatMetric(value)}</strong>
                <span>{key}</span>
              </div>
            ))}
          </div>
        </>
      ) : null}

      <h3>选项分布</h3>
      {bundle.choice_summary.length === 0 ? (
        <p className="emptyText">该问题没有结构化选项。</p>
      ) : (
        <div className="tableWrap">
          <table>
            <thead>
              <tr>
                <th>选项</th>
                <th>数量</th>
                <th>占比</th>
              </tr>
            </thead>
            <tbody>
              {bundle.choice_summary.map((choice) => (
                <tr key={choice.value}>
                  <td>{choice.value}</td>
                  <td>{choice.count}</td>
                  <td>{formatRate(choice.rate)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <h3>主观反馈</h3>
      {bundle.text_summary.count === 0 ? (
        <p className="emptyText">该节点没有主观答文本。</p>
      ) : (
        <div className="quoteList">
          <div className="quoteCount">{bundle.text_summary.count} 条文本，可作为一次 LLM 调用单元</div>
          {bundle.text_summary.samples.map((sample, index) => (
            <blockquote key={`${sample}-${index}`}>{sample}</blockquote>
          ))}
        </div>
      )}

      <h3>上下游关系</h3>
      <dl className="detailList">
        <dt>上游路径</dt>
        <dd>
          {bundle.upstream_path.length
            ? bundle.upstream_path.map((edge) => edge.label).join(" / ")
            : "当前节点暂无上游显式分支"}
        </dd>
        <dt>下游问题</dt>
        <dd>
          {bundle.downstream_questions.length
            ? bundle.downstream_questions.map((question) => question.display_name).join("、")
            : "当前节点暂无下游显式分支"}
        </dd>
      </dl>
    </section>
  );
}
