import { useMemo } from "react";
import type {
  AnalysisObjectDetailResponse,
  AnalysisObjectSummary,
  MonthDashboardResponse,
  RelatedAnalysisObjectsResponse,
  SemanticRunRequest,
} from "../types/workbench";
import { AnalysisObjectDetailPanel } from "./AnalysisObjectDetailPanel";
import { DrilldownOrRelatedPanel } from "./analysis/DrilldownOrRelatedPanel";
import { ObjectContextBar } from "./analysis/ObjectContextBar";
import { UniversalChart } from "./charts/UniversalChart";

type BoardWorkbenchPageProps = {
  month: string;
  selectedBoard: AnalysisObjectSummary | null;
  objects: AnalysisObjectSummary[];
  dashboard: MonthDashboardResponse | null;
  related: RelatedAnalysisObjectsResponse | null;
  relatedLoading: boolean;
  relatedError: string | null;
  detail: AnalysisObjectDetailResponse | null;
  detailLoading: boolean;
  detailError: string | null;
  semanticRunning: boolean;
  semanticRunError: string | null;
  semanticRunRequest: SemanticRunRequest;
  onSelectObject: (object: AnalysisObjectSummary) => void;
  onSelectBoard: (object: AnalysisObjectSummary) => void;
  onOpenRawData: () => void;
  onOpenHarness: () => void;
  onSemanticRunRequestChange: (patch: Partial<SemanticRunRequest>) => void;
  onRunSemantic: () => void;
};

export function BoardWorkbenchPage({
  month,
  selectedBoard,
  objects,
  dashboard,
  related,
  relatedLoading,
  relatedError,
  detail,
  detailLoading,
  detailError,
  semanticRunning,
  semanticRunError,
  semanticRunRequest,
  onSelectObject,
  onSelectBoard,
  onOpenRawData,
  onOpenHarness,
  onSemanticRunRequestChange,
  onRunSemantic,
}: BoardWorkbenchPageProps) {
  const boardObjects = useMemo(
    () => objects.filter((item) => item.analysis_level === "board"),
    [objects],
  );

  const localDirectChildren = useMemo(
    () =>
      selectedBoard
        ? objects.filter(
            (item) =>
              item.object_id !== selectedBoard.object_id &&
              item.parent_object_id === selectedBoard.object_id,
          )
        : boardObjects,
    [boardObjects, objects, selectedBoard],
  );

  const directChildren = related?.direct_children ?? localDirectChildren;
  const relatedRows = related?.related_objects ?? [];
  const structureGaps = related?.structure_gaps ?? [];

  const boardChartBuckets = useMemo(
    () => (dashboard?.board_metrics ?? []).map((item) => ({ label: item.display_name })),
    [dashboard?.board_metrics],
  );

  const boardChartSeries = useMemo(
    () => [
      {
        name: "NPS 化指标",
        data: (dashboard?.board_metrics ?? []).map((item) => toPercentPoint(item.metric.nps_like)),
        color: "#3A534E",
      },
    ],
    [dashboard?.board_metrics],
  );

  return (
    <main className="page-shell">
      <section className="page-toolbar" aria-labelledby="board-workbench-title">
        <div>
          <p className="eyebrow">Board Workbench</p>
          <h1 id="board-workbench-title">{selectedBoard?.display_name ?? "板块分析工作台"}</h1>
        </div>
        <div className="context-pills" aria-label="当前板块上下文">
          <span>{selectedBoard ? selectedBoard.analysis_level : "board"}</span>
          <span>{selectedBoard?.business_domain ?? "全部业务域"}</span>
          <span>{formatInteger(directChildren.length + relatedRows.length)} 个对象</span>
        </div>
      </section>

      <ObjectContextBar
        month={month}
        selectedObject={selectedBoard}
        boards={boardObjects}
        directCount={directChildren.length}
        relatedCount={relatedRows.length}
        gaps={structureGaps}
        onSelectBoard={onSelectBoard}
      />

      <section className="analysis-stack" aria-label="板块分析主线">
        <div className="panel">
          <div className="panel-head">
            <div>
              <p className="eyebrow">Hierarchy Drilldown</p>
              <h2>{selectedBoard ? "下钻与同域关联" : "板块级对象"}</h2>
            </div>
            <span>{selectedBoard ? "直属优先，关联兜底" : "选择一个板块进入下钻"}</span>
          </div>
          <DrilldownOrRelatedPanel
            directChildren={directChildren}
            relatedObjects={relatedRows}
            structureGaps={structureGaps}
            loading={relatedLoading}
            error={relatedError}
            onSelectObject={selectedBoard ? onSelectObject : onSelectBoard}
            onOpenRawData={onOpenRawData}
          />
        </div>

        <AnalysisObjectDetailPanel
          detail={detail}
          loading={detailLoading}
          error={detailError}
          semanticRunning={semanticRunning}
          semanticRunError={semanticRunError}
          semanticRunRequest={semanticRunRequest}
          onOpenHarness={onOpenHarness}
          onSemanticRunRequestChange={onSemanticRunRequestChange}
          onRunSemantic={onRunSemantic}
        />

        <div className="panel">
          <div className="panel-head">
            <div>
              <p className="eyebrow">Board Reference</p>
              <h2>同级板块参考</h2>
            </div>
            <span>仅板块级</span>
          </div>
          {dashboard?.board_metrics.length ? (
            <UniversalChart
              buckets={boardChartBuckets}
              series={boardChartSeries}
              chartType="bar"
              height={360}
            />
          ) : (
            <EmptyState title="暂无板块参考" text="右侧参考图只展示同级板块指标，当前月份没有数据。" />
          )}
        </div>
      </section>
    </main>
  );
}

function EmptyState({ title, text }: { title: string; text: string }) {
  return (
    <div className="empty-state">
      <strong>{title}</strong>
      <span>{text}</span>
    </div>
  );
}

function asNumberOrNull(value: unknown) {
  return typeof value === "number" && Number.isFinite(value) ? value : null;
}

function toPercentPoint(value: unknown) {
  const numberValue = asNumberOrNull(value);
  return numberValue === null ? null : Math.round(numberValue * 100);
}

function formatInteger(value: unknown) {
  const numberValue = asNumberOrNull(value);
  return numberValue === null ? "-" : new Intl.NumberFormat("zh-CN").format(numberValue);
}
