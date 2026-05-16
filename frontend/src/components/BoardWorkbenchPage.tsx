import { useMemo } from "react";
import type { ColDef, ValueFormatterParams } from "ag-grid-community";
import type {
  AnalysisObjectDetailResponse,
  AnalysisObjectSummary,
  MonthDashboardResponse,
  SemanticRunRequest,
} from "../types/workbench";
import { AnalysisObjectDetailPanel } from "./AnalysisObjectDetailPanel";
import { UniversalChart } from "./charts/UniversalChart";
import { AnalyticsGrid } from "./grid/AnalyticsGrid";

type BoardWorkbenchPageProps = {
  selectedBoard: AnalysisObjectSummary | null;
  objects: AnalysisObjectSummary[];
  dashboard: MonthDashboardResponse | null;
  detail: AnalysisObjectDetailResponse | null;
  detailLoading: boolean;
  detailError: string | null;
  semanticRunning: boolean;
  semanticRunError: string | null;
  semanticRunRequest: SemanticRunRequest;
  onSelectObject: (object: AnalysisObjectSummary) => void;
  onOpenHarness: () => void;
  onSemanticRunRequestChange: (patch: Partial<SemanticRunRequest>) => void;
  onRunSemantic: () => void;
};

export function BoardWorkbenchPage({
  selectedBoard,
  objects,
  dashboard,
  detail,
  detailLoading,
  detailError,
  semanticRunning,
  semanticRunError,
  semanticRunRequest,
  onSelectObject,
  onOpenHarness,
  onSemanticRunRequestChange,
  onRunSemantic,
}: BoardWorkbenchPageProps) {
  const boardObjects = useMemo(
    () => objects.filter((item) => item.analysis_level === "board"),
    [objects],
  );

  const drilldownRows = useMemo(() => {
    if (!selectedBoard) return boardObjects;

    const directChildren = objects.filter(
      (item) =>
        item.object_id !== selectedBoard.object_id &&
        item.parent_object_id === selectedBoard.object_id,
    );

    return directChildren;
  }, [boardObjects, objects, selectedBoard]);

  const columns = useMemo<ColDef<AnalysisObjectSummary>[]>(
    () => [
      {
        field: "display_name",
        headerName: "分析对象",
        pinned: "left",
        minWidth: 220,
        flex: 1.5,
        tooltipField: "display_name",
      },
      { field: "analysis_level", headerName: "层级", width: 118 },
      {
        field: "answered_count",
        headerName: "作答",
        width: 96,
        type: "rightAligned",
        valueFormatter: integerFormatter,
      },
      {
        field: "reached_count",
        headerName: "触达",
        width: 96,
        type: "rightAligned",
        valueFormatter: integerFormatter,
      },
      { field: "business_domain", headerName: "业务域", minWidth: 130, flex: 1 },
      { field: "comparable_group", headerName: "可比较分组", minWidth: 150, flex: 1 },
    ],
    [],
  );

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
          <span>{formatInteger(drilldownRows.length)} 个对象</span>
        </div>
      </section>

      {selectedBoard ? (
        <section className="board-context" aria-label="已选板块">
          <div>
            <span>当前板块</span>
            <strong>{selectedBoard.display_name}</strong>
          </div>
          <div>
            <span>可比较分组</span>
            <strong>{selectedBoard.comparable_group || "-"}</strong>
          </div>
          <div>
            <span>触达 / 作答</span>
            <strong>
              {formatInteger(selectedBoard.reached_count)} / {formatInteger(selectedBoard.answered_count)}
            </strong>
          </div>
        </section>
      ) : null}

      <section className="analysis-stack" aria-label="板块分析主线">
        <div className="panel">
          <div className="panel-head">
            <div>
              <p className="eyebrow">Hierarchy Drilldown</p>
              <h2>{selectedBoard ? "下级分析对象" : "板块级对象"}</h2>
            </div>
            <span>{selectedBoard ? "仅展示直属子对象" : "选择一个板块进入下钻"}</span>
          </div>
          {drilldownRows.length ? (
            <AnalyticsGrid
              rows={drilldownRows}
              columns={columns}
              height={560}
              onRowClick={onSelectObject}
            />
          ) : (
            <EmptyState title="暂无直属下钻对象" text="该板块当前没有可安全比较的直属子对象。" />
          )}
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

function integerFormatter(params: ValueFormatterParams<AnalysisObjectSummary, number | null>) {
  return formatInteger(params.value);
}
