import type { AnalysisObjectSummary, StructureGap } from "../../types/workbench";
import { CapabilityChips } from "./CapabilityChips";

type DrilldownOrRelatedPanelProps = {
  directChildren: AnalysisObjectSummary[];
  relatedObjects: AnalysisObjectSummary[];
  structureGaps: StructureGap[];
  loading: boolean;
  error: string | null;
  onSelectObject: (object: AnalysisObjectSummary) => void;
  onOpenRawData: () => void;
};

export function DrilldownOrRelatedPanel({
  directChildren,
  relatedObjects,
  structureGaps,
  loading,
  error,
  onSelectObject,
  onOpenRawData,
}: DrilldownOrRelatedPanelProps) {
  const rows = directChildren.length ? directChildren : relatedObjects;
  const mode = directChildren.length ? "直属下钻" : "同域关联";

  if (loading) {
    return (
      <div className="empty-state">
        <strong>正在加载结构关系</strong>
        <span>正在读取直属对象、同域关联和问卷结构缺口。</span>
      </div>
    );
  }

  if (error) {
    return (
      <div className="empty-state">
        <strong>结构关系加载失败</strong>
        <span>{error}</span>
      </div>
    );
  }

  return (
    <div className="drilldown-panel">
      {rows.length ? (
        <div className="related-object-list">
          {rows.map((object) => (
            <button
              className="related-object-card"
              key={object.object_id}
              type="button"
              onClick={() => onSelectObject(object)}
            >
              <span>
                <strong>{object.display_name}</strong>
                <small>{mode === "同域关联" ? "未确认归属 · " : ""}{object.survey_path.join(" > ")}</small>
              </span>
              <span className="related-object-card__meta">
                <small>{object.analysis_level}</small>
                <strong>{formatInteger(object.answered_count)}</strong>
              </span>
              <CapabilityChips object={object} />
            </button>
          ))}
        </div>
      ) : (
        <div className="empty-state">
          <strong>暂无可下钻对象</strong>
          <span>没有直属对象或同域关联对象时，请从原始数据和结构缺口继续验证。</span>
          <button className="nps-secondary-button" type="button" onClick={onOpenRawData}>
            查看原始数据
          </button>
        </div>
      )}

      {structureGaps.length ? (
        <div className="governance-gap-list">
          <div className="panel-head panel-head--flat">
            <div>
              <p className="eyebrow">Governance</p>
              <h2>结构缺口</h2>
            </div>
            <span>{formatInteger(structureGaps.length)} 项</span>
          </div>
          {structureGaps.slice(0, 5).map((gap) => (
            <article key={gap.gap_key}>
              <strong>{gap.display_name}</strong>
              <p>{gap.summary}</p>
              <small>{gap.suggested_action}</small>
            </article>
          ))}
        </div>
      ) : null}
    </div>
  );
}

function formatInteger(value: unknown) {
  return typeof value === "number" && Number.isFinite(value)
    ? new Intl.NumberFormat("zh-CN").format(value)
    : "-";
}
