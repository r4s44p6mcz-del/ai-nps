import { useMemo } from "react";
import type {
  AnalysisObjectSummary,
  MonthDashboardResponse,
  MonthSummary,
} from "../types/workbench";
import { BoardObjectMatrix } from "./analysis/BoardObjectMatrix";

type MonthDashboardPageProps = {
  months: MonthSummary[];
  selectedMonth: string;
  dashboard: MonthDashboardResponse | null;
  objects: AnalysisObjectSummary[];
  onMonthChange: (month: string) => void;
  onSelectBoard: (object: AnalysisObjectSummary) => void;
};

export function MonthDashboardPage({
  months,
  selectedMonth,
  dashboard,
  objects,
  onMonthChange,
  onSelectBoard,
}: MonthDashboardPageProps) {
  const boardRows = useMemo(
    () => objects.filter((item) => item.analysis_level === "board"),
    [objects],
  );

  const overall = dashboard?.overall?.metric;
  const selectedMonthSummary = months.find((month) => month.period_key === selectedMonth);
  const warnings = dashboard?.data_quality_warnings ?? selectedMonthSummary?.data_quality_warnings ?? [];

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
          <small>{formatInteger(overall?.n ?? dashboard?.response_count)} 样本</small>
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

      <section className="analysis-stack" aria-label="月度分析主线">
        <div className="panel">
          <div className="panel-head">
            <div>
              <p className="eyebrow">Same Level</p>
              <h2>同级板块对象矩阵</h2>
            </div>
            <span>同层比较，不混用层级</span>
          </div>
          {boardRows.length ? (
            <BoardObjectMatrix
              boards={boardRows}
              metrics={dashboard?.board_metrics ?? []}
              objects={objects}
              onSelectBoard={onSelectBoard}
            />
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

function asNumberOrNull(value: unknown) {
  return typeof value === "number" && Number.isFinite(value) ? value : null;
}

function formatPercentPoint(value: unknown) {
  const numberValue = asNumberOrNull(value);
  return numberValue === null ? "-" : String(Math.round(numberValue * 100));
}

function formatInteger(value: unknown) {
  const numberValue = asNumberOrNull(value);
  return numberValue === null ? "-" : new Intl.NumberFormat("zh-CN").format(numberValue);
}
