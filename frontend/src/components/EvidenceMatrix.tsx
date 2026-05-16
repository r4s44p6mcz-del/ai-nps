import type { EvidenceItem } from "../api";

export function EvidenceMatrix({ evidence }: { evidence: EvidenceItem[] }) {
  return (
    <section className="panel widePanel" id="evidence-matrix">
      <div className="panelHeader">
        <h2>证据矩阵</h2>
        <span>{evidence.length} 条证据</span>
      </div>
      <div className="tableWrap">
        <table>
          <thead>
            <tr>
              <th>证据类型</th>
              <th>支持状态</th>
              <th>说明</th>
            </tr>
          </thead>
          <tbody>
            {evidence.map((item, index) => (
              <tr key={`${item.evidence_type ?? "evidence"}-${index}`}>
                <td>{item.evidence_type ?? "-"}</td>
                <td>
                  <span className="statusPill small">{item.support_status ?? "-"}</span>
                </td>
                <td>{item.summary ?? "-"}</td>
              </tr>
            ))}
            {evidence.length === 0 ? (
              <tr>
                <td colSpan={3}>暂无证据数据</td>
              </tr>
            ) : null}
          </tbody>
        </table>
      </div>
    </section>
  );
}
