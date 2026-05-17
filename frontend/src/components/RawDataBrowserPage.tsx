import { useMemo } from "react";
import type { ColDef, ValueFormatterParams } from "ag-grid-community";
import type {
  DataObjectDetail,
  DataObjectRowsPage,
  DataObjectSummary,
  SqlCopilotResponse,
} from "../types/workbench";
import { AnalyticsGrid } from "./grid/AnalyticsGrid";
import { DataObjectCatalog } from "./raw-data/DataObjectCatalog";
import { DataObjectDetailPanel } from "./raw-data/DataObjectDetailPanel";
import { SqlCopilotPanel } from "./raw-data/SqlCopilotPanel";

type RawDataBrowserPageProps = {
  month: string;
  objects: DataObjectSummary[];
  selectedObjectKey: string;
  detail: DataObjectDetail | null;
  rowsPage: DataObjectRowsPage | null;
  detailLoading: boolean;
  rowsLoading: boolean;
  error: string | null;
  sqlResult: SqlCopilotResponse | null;
  sqlLoading: boolean;
  sqlError: string | null;
  onSelectObject: (key: string) => void;
  onPreviewSql: (prompt: string, scenarioKey?: string) => void;
};

export function RawDataBrowserPage({
  month,
  objects,
  selectedObjectKey,
  detail,
  rowsPage,
  detailLoading,
  rowsLoading,
  error,
  sqlResult,
  sqlLoading,
  sqlError,
  onSelectObject,
  onPreviewSql,
}: RawDataBrowserPageProps) {
  const rows = rowsPage?.rows ?? [];
  const columns = useMemo<ColDef<Record<string, unknown>>[]>(
    () =>
      Object.keys(rows[0] ?? {}).map((key) => ({
        field: key,
        headerName: key,
        minWidth: key.includes("text") || key.includes("summary") ? 240 : 140,
        flex: key.includes("text") || key.includes("summary") ? 1 : undefined,
        valueFormatter: (params) => formatCell(params.value),
      })),
    [rows],
  );

  function handleDownload() {
    const csv = toCsv(rows);
    const blob = new Blob([`\ufeff${csv}`], { type: "text/csv;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = `nps-${selectedObjectKey}-${rowsPage?.period_key ?? (month || "month")}.csv`;
    anchor.click();
    URL.revokeObjectURL(url);
  }

  return (
    <main className="page-shell nps-raw-page">
      <section className="page-toolbar" aria-labelledby="raw-data-title">
        <div>
          <p className="eyebrow">Database Object Workbench</p>
          <h1 id="raw-data-title">原始数据与查询验证</h1>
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

      {error ? <div className="notice error">数据对象加载失败：{error}</div> : null}

      <section className="raw-object-workbench">
        <DataObjectCatalog
          objects={objects}
          selectedKey={selectedObjectKey}
          onSelect={onSelectObject}
        />

        <section className="data-object-grid-panel panel">
          <div className="panel-head">
            <div>
              <p className="eyebrow">Rows</p>
              <h2>{detail?.title ?? selectedObjectKey}</h2>
            </div>
            <span>
              {rowsLoading ? "加载中" : `${formatInteger(rows.length)} 行 / total ${formatInteger(rowsPage?.total)}`}
            </span>
          </div>
          {rows.length && columns.length ? (
            <AnalyticsGrid rows={rows} columns={columns} height={680} />
          ) : (
            <div className="empty-state">
              <strong>{rowsLoading ? "正在加载样例数据" : "暂无对象行"}</strong>
              <span>请选择数据库对象或等待样例数据加载。</span>
            </div>
          )}
        </section>

        <aside className="raw-object-side">
          <DataObjectDetailPanel detail={detail} loading={detailLoading} error={error} />
          <SqlCopilotPanel
            objectKey={selectedObjectKey}
            result={sqlResult}
            loading={sqlLoading}
            error={sqlError}
            onPreview={onPreviewSql}
          />
        </aside>
      </section>
    </main>
  );
}

function toCsv(rows: Array<Record<string, unknown>>) {
  const headers = Object.keys(rows[0] ?? {});
  const lines = rows.map((row) => headers.map((header) => escapeCsvCell(row[header])).join(","));
  return [headers.join(","), ...lines].join("\n");
}

function escapeCsvCell(value: unknown) {
  const normalized = value === null || value === undefined ? "" : formatRawValue(value);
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

function formatCell(paramsValue: ValueFormatterParams<Record<string, unknown>, unknown>["value"]) {
  if (paramsValue === null || paramsValue === undefined || paramsValue === "") return "-";
  return formatRawValue(paramsValue);
}

function formatRawValue(value: unknown) {
  if (Array.isArray(value)) return value.join(" > ");
  if (typeof value === "object" && value !== null) return JSON.stringify(value);
  return String(value);
}
