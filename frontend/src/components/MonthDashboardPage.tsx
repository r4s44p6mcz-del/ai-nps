import { useMemo } from "react";
import type { ColDef, ValueFormatterParams } from "ag-grid-community";
import type {
  AnalysisObjectSummary,
  MonthDashboardResponse,
  MonthSummary,
} from "../types/workbench";
import { UniversalChart } from "./charts/UniversalChart";
import { AnalyticsGrid } from "./grid/AnalyticsGrid";

type MonthDashboardPageProps = {
  months: MonthSummary[];
  selectedMonth: string;
  dashboard: MonthDashboardResponse | null;
  objects: AnalysisObjectSummary[];
  onMonthChange: (month: string) => void;
  onSelectBoard: (object: AnalysisObjectSummary) => void;
};

type BoardGridRow = AnalysisObjectSummary & {
  metricNpsLike: number | null;
  metricMean: number | null;
  metricSample: number | null;
};

export function MonthDashboardPage({
  months,
  selectedMonth,
  dashboard,
  objects,
  onMonthChange,
  onSelectBoard,
}: MonthDashboardPageProps) {
  const boardMetricById = useMemo(
    () => new Map((dashboard?.board_metrics ?? []).map((item) => [item.object_id, item])),
    [dashboard?.board_metrics],
  );

  const boardRows = useMemo<BoardGridRow[]>(
    () =>
      objects
        .filter((item) => item.analysis_level === "board")
        .map((item) => {
          const metric = boardMetricById.get(item.object_id)?.metric;
          return {
            ...item,
            metricNpsLike: asNumberOrNull(metric?.nps_like),
            metricMean: asNumberOrNull(metric?.mean),
            metricSample: asNumberOrNull(metric?.n),
          };
        }),
    [boardMetricById, objects],
  );

  const chartBuckets = useMemo(
    () => (dashboard?.board_metrics ?? []).map((item) => ({ label: compactLabel(item.display_name) })),
    [dashboard?.board_metrics],
  );

  const chartSeries = useMemo(
    () => [
      {
        name: "NPS 化指标",
        data: (dashboard?.board_metrics ?? []).map((item) => toPercentPoint(item.metric.nps_like)),
        color: "#B4D719",
      },
    ],
    [dashboard?.board_metrics],
  );

  const columns = useMemo<ColDef<BoardGridRow>[]>(
    () => [
      {
        field: "display_name",
        headerName: "板块",
        pinned: "left",
        minWidth: 180,
        flex: 1.4,
        tooltipField: "display_name",
      },
      {
        field: "metricNpsLike",
        headerName: "NPS 化",
        width: 112,
        type: "rightAligned",
        valueFormatter: percentPointFormatter,
      },
      {
        field: "metricMean",
        headerName: "均值",
        width: 96,
        type: "rightAligned",
        valueFormatter: fixedOneFormatter,
      },
      {
        field: "metricSample",
        headerName: "样本",
        width: 96,
        type: "rightAligned",
        valueFormatter: integerFormatter,
      },
      {
        field: "answered_count",
        headerName: "作答",
        width: 96,
        type: "rightAligned",
        valueFormatter: integerFormatter,
      },
      { field: "business_domain", headerName: "业务域", minWidth: 130, flex: 1 },
      { field: "comparable_group", headerName: "可比较分组", minWidth: 150, flex: 1 },
    ],
    [],
  );

  const overall = dashboard?.overall?.metric;
  const selectedMonthSummary = months.find((month) => month.period_key === selectedMonth);
  const warnings = dashboard?.data_quality_warnings ?? selectedMonthSummary?.data_quality_warnings ?? [];
  const hasBoardMetrics = Boolean(dashboard?.board_metrics.length);

  return (
    <main className="page-shell">
      <section className="page-toolbar" aria-labelledby="month-dashboard-title">
        <div>
          <p className="eyebrow">Month Axis</p>
          <h1 id="month-dashboard-title">月度经营驾驶舱</h1>
        </div>
        <label className="month-select">
          <span>分析月份</span>
          <select
            value={selectedMonth}
            onChange={(event) => onMonthChange(event.target.value)}
            disabled={!months.length}
          >
            {!months.length ? <option value="">暂无月份</option> : null}
            {months.map((month) => (
              <option key={month.period_key} value={month.period_key}>
                {month.period_key} · {formatInteger(month.response_count)} 样本
              </option>
            ))}
          </select>
        </label>
      </section>

      {warnings.length ? (
        <section className="quality-strip" aria-label="数据质量提示">
          {warnings.map((warning) => (
            <span key={warning}>{warning}</span>
          ))}
        </section>
      ) : null}

      <section className="metric-strip" aria-label="月度核心指标">
        <article className="metric-card metric-card--primary">
          <span>整体 NPS 化指标</span>
          <strong>{formatPercentPoint(overall?.nps_like)}</strong>
          <small>{formatInteger(overall?.n ?? dashboard?.response_count ?? 0)} 样本</small>
        </article>
        <article className="metric-card">
          <span>Promoter</span>
          <strong>{formatInteger(overall?.promoter_count)}</strong>
          <small>9-10 分</small>
        </article>
        <article className="metric-card">
          <span>Passive</span>
          <strong>{formatInteger(overall?.passive_count)}</strong>
          <small>7-8 分</small>
        </article>
        <article className="metric-card metric-card--danger">
          <span>Detractor</span>
          <strong>{formatInteger(overall?.detractor_count)}</strong>
          <small>0-6 分</small>
        </article>
      </section>

      <section className="split-layout">
        <div className="panel">
          <div className="panel-head">
            <div>
              <p className="eyebrow">Same Level</p>
              <h2>板块 NPS 化指标</h2>
            </div>
            <span>{formatInteger(dashboard?.board_metrics.length ?? 0)} 个板块</span>
          </div>
          {hasBoardMetrics ? (
            <UniversalChart buckets={chartBuckets} series={chartSeries} height={340} />
          ) : (
            <EmptyState title="暂无板块指标" text="当前月份还没有可比较的板块级指标。" />
          )}
        </div>

        <div className="panel">
          <div className="panel-head">
            <div>
              <p className="eyebrow">Board Objects</p>
              <h2>板块对象</h2>
            </div>
            <span>点击行进入分析</span>
          </div>
          {boardRows.length ? (
            <AnalyticsGrid rows={boardRows} columns={columns} height={340} onRowClick={onSelectBoard} />
          ) : (
            <EmptyState title="暂无板块对象" text="当前月份未返回 analysis_level 为 board 的分析对象。" />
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

function compactLabel(value: string) {
  return value.length > 16 ? `${value.slice(0, 15)}...` : value;
}

function asNumberOrNull(value: unknown) {
  return typeof value === "number" && Number.isFinite(value) ? value : null;
}

function toPercentPoint(value: unknown) {
  const numberValue = asNumberOrNull(value);
  return numberValue === null ? 0 : Math.round(numberValue * 100);
}

function formatPercentPoint(value: unknown) {
  const numberValue = asNumberOrNull(value);
  return numberValue === null ? "-" : String(Math.round(numberValue * 100));
}

function formatInteger(value: unknown) {
  const numberValue = asNumberOrNull(value);
  return numberValue === null ? "0" : new Intl.NumberFormat("zh-CN").format(numberValue);
}

function percentPointFormatter(params: ValueFormatterParams<BoardGridRow, number | null>) {
  return params.value === null || params.value === undefined ? "-" : formatPercentPoint(params.value);
}

function fixedOneFormatter(params: ValueFormatterParams<BoardGridRow, number | null>) {
  return params.value === null || params.value === undefined ? "-" : params.value.toFixed(1);
}

function integerFormatter(params: ValueFormatterParams<BoardGridRow, number | null>) {
  return params.value === null || params.value === undefined ? "0" : formatInteger(params.value);
}
