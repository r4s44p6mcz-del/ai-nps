import { useMemo } from "react";
import type { ColDef, ValueFormatterParams } from "ag-grid-community";
import type { RawAnswerPage } from "../types/workbench";
import { AnalyticsGrid } from "./grid/AnalyticsGrid";

type RawAnswerRow = RawAnswerPage["rows"][number];

type RawDataBrowserPageProps = {
  month: string;
  page: RawAnswerPage | null;
  onOpenHarness: () => void;
};

export function RawDataBrowserPage({ month, page, onOpenHarness }: RawDataBrowserPageProps) {
  const rows = page?.rows ?? [];
  const columns = useMemo<ColDef<RawAnswerRow>[]>(
    () => [
      {
        headerName: "source_id / response_id",
        minWidth: 220,
        pinned: "left",
        valueGetter: (params) =>
          [params.data?.source_id, params.data?.response_id].filter(isPresent).join(" / "),
        valueFormatter: textFormatter,
      },
      { field: "period_key", headerName: "period_key", width: 124, valueFormatter: textFormatter },
      {
        field: "business_domain",
        headerName: "business_domain",
        minWidth: 150,
        valueFormatter: textFormatter,
      },
      {
        field: "survey_path",
        headerName: "survey_path",
        minWidth: 220,
        flex: 1,
        valueFormatter: (params) => formatPath(params.value),
      },
      {
        field: "question_text",
        headerName: "question_text",
        minWidth: 260,
        flex: 1.4,
        tooltipField: "question_text",
        valueFormatter: textFormatter,
      },
      { field: "answer_kind", headerName: "answer_kind", width: 132, valueFormatter: textFormatter },
      {
        field: "answer_value",
        headerName: "answer_value",
        minWidth: 140,
        valueFormatter: textFormatter,
      },
      {
        field: "option_label",
        headerName: "option_label",
        minWidth: 160,
        valueFormatter: textFormatter,
      },
      {
        field: "text_value",
        headerName: "text_value",
        minWidth: 220,
        flex: 1,
        tooltipField: "text_value",
        valueFormatter: textFormatter,
      },
      { field: "node_state", headerName: "node_state", width: 132, valueFormatter: textFormatter },
    ],
    [],
  );

  function handleDownload() {
    const csv = toCsv(rows);
    const blob = new Blob([csv], { type: "text/csv;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = `nps-raw-answers-${page?.period_key ?? (month || "month")}.csv`;
    anchor.click();
    URL.revokeObjectURL(url);
  }

  return (
    <main className="page-shell nps-raw-page">
      <section className="page-toolbar" aria-labelledby="raw-data-title">
        <div>
          <p className="eyebrow">Raw Answer Validation</p>
          <h1 id="raw-data-title">原始数据浏览</h1>
        </div>
        <button
          className="nps-secondary-button"
          type="button"
          onClick={handleDownload}
          disabled={!rows.length}
        >
          下载当前 CSV
        </button>
      </section>

      <section className="nps-raw-context" aria-label="原始数据分页上下文">
        <div>
          <span>月份</span>
          <strong>{page?.period_key ?? (month || "-")}</strong>
        </div>
        <div>
          <span>total 样本</span>
          <strong>{formatInteger(page?.total)}</strong>
        </div>
        <div>
          <span>样本页大小</span>
          <strong>{formatInteger(page?.limit)}</strong>
        </div>
        <div>
          <span>样本 offset</span>
          <strong>{formatInteger(page?.offset)}</strong>
        </div>
        <div>
          <span>展示答案行数</span>
          <strong>{formatInteger(rows.length)}</strong>
        </div>
      </section>

      <section className="nps-harness-inline" aria-label="模型透明度入口">
        <div>
          <p className="eyebrow">Harness Pattern</p>
          <h2>模型节点透明度</h2>
          <p>
            当前页面保留 LLM 介入时的审计入口。只有当分析 Pipeline 进入具体模型节点后，
            才会出现 prompt、模型、上下文和原始输出；这里不创建独立任务列表。
          </p>
        </div>
        <button className="nps-secondary-button" type="button" onClick={onOpenHarness}>
          查看透明度占位
        </button>
      </section>

      <section className="panel">
        <div className="panel-head">
          <div>
            <p className="eyebrow">Readable Long Table</p>
            <h2>同一月份下的答案长表</h2>
          </div>
          <span>用于验证指标、选项分布与主观文本证据</span>
        </div>
        {rows.length ? (
          <AnalyticsGrid rows={rows} columns={columns} height={620} />
        ) : (
          <div className="empty-state">
            <strong>暂无原始答案行</strong>
            <span>当前月份的 raw answers 还未加载，或接口没有返回可展示答案。</span>
          </div>
        )}
      </section>
    </main>
  );
}

function toCsv(rows: RawAnswerRow[]) {
  const headers = [
    "source_id",
    "response_id",
    "period_key",
    "business_domain",
    "survey_path",
    "question_text",
    "answer_kind",
    "answer_value",
    "option_label",
    "text_value",
    "node_state",
  ];

  const lines = rows.map((row) =>
    [
      row.source_id,
      row.response_id,
      row.period_key,
      row.business_domain,
      row.survey_path.join(" > "),
      row.question_text,
      row.answer_kind,
      row.answer_value,
      row.option_label,
      row.text_value,
      row.node_state,
    ]
      .map(escapeCsvCell)
      .join(","),
  );

  return [headers.join(","), ...lines].join("\n");
}

function escapeCsvCell(value: unknown) {
  const normalized = value === null || value === undefined ? "" : String(value);
  return `"${normalized.replace(/"/g, '""')}"`;
}

function formatInteger(value: unknown) {
  return typeof value === "number" && Number.isFinite(value)
    ? new Intl.NumberFormat("zh-CN").format(value)
    : "-";
}

function formatPath(value: unknown) {
  return Array.isArray(value) && value.length ? value.join(" > ") : "-";
}

function textFormatter(params: ValueFormatterParams<RawAnswerRow, unknown>) {
  const value = params.value;
  if (value === null || value === undefined || value === "") return "-";
  return String(value);
}

function isPresent(value: unknown): value is string | number {
  return value !== null && value !== undefined && value !== "";
}
