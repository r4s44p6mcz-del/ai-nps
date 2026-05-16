import type { EnduranceAnalysis } from "../api";

function formatMetric(value: number | undefined, digits = 2) {
  if (typeof value !== "number" || Number.isNaN(value)) return "-";
  return Number.isInteger(value) ? String(value) : value.toFixed(digits);
}

export function NodeAnalysisPanel({ analysis }: { analysis?: EnduranceAnalysis }) {
  const metrics = analysis?.metrics ?? {};
  return (
    <section className="panel" id="node-analysis">
      <div className="panelHeader">
        <h2>续航补能节点分析</h2>
        <span>{analysis?.subject ?? "Demo"}</span>
      </div>
      <div className="metricGrid">
        <div>
          <strong>{formatMetric(metrics.n, 0)}</strong>
          <span>样本数</span>
        </div>
        <div>
          <strong>{formatMetric(metrics.mean)}</strong>
          <span>均值</span>
        </div>
        <div>
          <strong>{formatMetric(metrics.low_rate_0_8)}</strong>
          <span>0-8低分率</span>
        </div>
        <div>
          <strong>{formatMetric(metrics.nps_like)}</strong>
          <span>NPS-like</span>
        </div>
      </div>
    </section>
  );
}
