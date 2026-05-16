import type { EvidenceSetResponse } from "../types/workbench";

function textValue(record: Record<string, unknown>, key: string, fallback = "-") {
  const value = record[key];
  if (value === null || value === undefined || value === "") return fallback;
  if (Array.isArray(value)) return value.join("、");
  if (typeof value === "object") return JSON.stringify(value);
  return String(value);
}

export function EvidenceSetPanel({ evidenceSet }: { evidenceSet?: EvidenceSetResponse }) {
  return (
    <section className="panel evidenceSetPanel" id="evidence-set">
      <div className="panelHeader">
        <div>
          <p className="eyebrow">结果评测</p>
          <h2>证据链与问题卡片</h2>
        </div>
        <span>
          {(evidenceSet?.evidence.length ?? 0) + (evidenceSet?.issue_candidates.length ?? 0)} 条记录
        </span>
      </div>

      {!evidenceSet ? <p className="emptyText">正在等待证据集。</p> : null}

      {evidenceSet?.evidence.length ? (
        <>
          <h3>证据矩阵</h3>
          <div className="evidenceList">
            {evidenceSet.evidence.slice(0, 4).map((item, index) => (
              <article key={index}>
                <strong>{textValue(item, "evidence_type", "evidence")}</strong>
                <span>{textValue(item, "support_status", "unknown")}</span>
                <p>{textValue(item, "summary")}</p>
              </article>
            ))}
          </div>
        </>
      ) : null}

      {evidenceSet?.issue_candidates.length ? (
        <>
          <h3>候选问题</h3>
          <div className="issueCandidateList">
            {evidenceSet.issue_candidates.slice(0, 3).map((item, index) => (
              <article key={index}>
                <strong>{textValue(item, "title", "候选问题")}</strong>
                <p>{textValue(item, "problem_definition", textValue(item, "问题定义"))}</p>
              </article>
            ))}
          </div>
        </>
      ) : null}
    </section>
  );
}
