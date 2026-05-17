import type {
  AnalysisObjectSummary,
  MetricSnapshot,
  StructureGap,
} from "../../types/workbench";
import { CapabilityChips } from "./CapabilityChips";
import { EmbeddedMetricCell } from "./EmbeddedMetricCell";

type BoardObjectMatrixProps = {
  boards: AnalysisObjectSummary[];
  metrics: MetricSnapshot[];
  objects: AnalysisObjectSummary[];
  gaps?: StructureGap[];
  onSelectBoard: (object: AnalysisObjectSummary) => void;
};

export function BoardObjectMatrix({
  boards,
  metrics,
  objects,
  gaps = [],
  onSelectBoard,
}: BoardObjectMatrixProps) {
  const metricById = new Map(metrics.map((item) => [item.object_id, item]));

  if (!boards.length) {
    return (
      <div className="empty-state">
        <strong>暂无板块对象</strong>
        <span>当前月份未返回 board 层级分析对象。</span>
      </div>
    );
  }

  return (
    <div className="board-matrix">
      {boards.map((board) => {
        const metric = metricById.get(board.object_id)?.metric;
        const childCount = objects.filter((item) => item.parent_object_id === board.object_id).length;
        const relatedCount = objects.filter(
          (item) =>
            item.object_id !== board.object_id &&
            item.business_domain === board.business_domain &&
            item.analysis_level !== "board" &&
            item.analysis_level !== "overall",
        ).length;
        const gapCount = gaps.filter(
          (gap) => gap.question_id === board.object_id || gap.business_domain === board.business_domain,
        ).length;

        return (
          <button
            className="board-matrix-row"
            key={board.object_id}
            type="button"
            onClick={() => onSelectBoard(board)}
          >
            <span className="board-matrix-row__identity">
              <strong>{board.display_name}</strong>
              <small>{formatPath(board.survey_path)}</small>
            </span>
            <EmbeddedMetricCell
              npsLike={asNumber(metric?.nps_like)}
              mean={asNumber(metric?.mean)}
              sample={asNumber(metric?.n)}
              promoter={asNumber(metric?.promoter_count)}
              passive={asNumber(metric?.passive_count)}
              detractor={asNumber(metric?.detractor_count)}
            />
            <span className="board-matrix-row__status">
              <strong>{sampleStatus(asNumber(metric?.n), board.answered_count)}</strong>
              <small>
                直属 {formatInteger(childCount)} · 关联 {formatInteger(relatedCount)} · 缺口{" "}
                {formatInteger(gapCount)}
              </small>
            </span>
            <CapabilityChips object={board} relatedCount={relatedCount} gapCount={gapCount} />
            <span className="board-matrix-row__action">进入板块</span>
          </button>
        );
      })}
    </div>
  );
}

function sampleStatus(metricSample: number | null, answeredCount: number) {
  const sample = metricSample ?? answeredCount;
  if (!sample) return "无样本";
  if (sample < 30) return "小样本";
  return "可比较";
}

function formatPath(path: string[]) {
  return path.length ? path.join(" > ") : "-";
}

function formatInteger(value: unknown) {
  const numberValue = asNumber(value);
  return numberValue === null ? "-" : new Intl.NumberFormat("zh-CN").format(numberValue);
}

function asNumber(value: unknown) {
  return typeof value === "number" && Number.isFinite(value) ? value : null;
}
