import { useMemo } from "react";
import type { ColDef, ValueFormatterParams } from "ag-grid-community";
import type { RawAnswerPage } from "../types/workbench";
import { AnalyticsGrid } from "./grid/AnalyticsGrid";

type RawAnswerRow = RawAnswerPage["rows"][number];

type RawDataBrowserPageProps = {
  month: string;
  page: RawAnswerPage | null;
};

export function RawDataBrowserPage({ month, page }: RawDataBrowserPageProps) {
  const rows = page?.rows ?? [];
  const columns = useMemo<ColDef<RawAnswerRow>[]>(
    () => [
      {
        headerName: "样本",
        minWidth: 148,
        pinned: "left",
        tooltipValueGetter: (params) =>
          [params.data?.source_id, params.data?.response_id].filter(isPresent).join(" / ") || "-",
        valueGetter: (params) => params.data?.source_id ?? params.data?.response_id,
        valueFormatter: (params) => formatSampleId(params.value),
      },
      {
        field: "response_id",
        headerName: "response_id",
        minWidth: 156,
        tooltipField: "response_id",
        valueFormatter: (params) => formatSampleId(params.value),
      },
      {
        field: "source_id",
        headerName: "source_id",
        minWidth: 172,
        tooltipField: "source_id",
        valueFormatter: (params) => formatSampleId(params.value),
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
    const blob = new Blob([`\ufeff${csv}`], { type: "text/csv;charset=utf-8" });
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
  const escapedFormula = escapeSpreadsheetFormula(normalized);
  return `"${escapedFormula.replace(/"/g, '""')}"`;
}

function escapeSpreadsheetFormula(value: string) {
  const firstMeaningfulChar = value.trimStart()[0];
  return firstMeaningfulChar && ["=", "+", "-", "@", "\t", "\r"].includes(firstMeaningfulChar)
    ? `'${value}`
    : value;
}

function formatInteger(value: unknown) {
  return typeof value === "number" && Number.isFinite(value)
    ? new Intl.NumberFormat("zh-CN").format(value)
    : "-";
}

function formatPath(value: unknown) {
  return Array.isArray(value) && value.length ? value.join(" > ") : "-";
}

function formatSampleId(value: unknown) {
  if (!isPresent(value)) return "-";
  const text = String(value);
  return text.length > 18 ? `...${text.slice(-14)}` : text;
}

function textFormatter(params: ValueFormatterParams<RawAnswerRow, unknown>) {
  const value = params.value;
  if (value === null || value === undefined || value === "") return "-";
  return String(value);
}

function isPresent(value: unknown): value is string | number {
  return value !== null && value !== undefined && value !== "";
}
