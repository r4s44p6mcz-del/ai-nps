import fs from "node:fs/promises";
import { FileBlob, SpreadsheetFile, Workbook } from "@oai/artifact-tool";

const dataPath = "/Users/yr/ai/nps/outputs/nps_neutral_semantics/neutral_semantics_results.json";
const outputDir = "/Users/yr/ai/nps/outputs/nps_neutral_semantics";
const outputPath = `${outputDir}/4月NPS中立评分主观语义分析.xlsx`;

const payload = JSON.parse(await fs.readFile(dataPath, "utf8"));
const workbook = Workbook.create();

function getSheet(name) {
  return workbook.worksheets.getOrAdd(name, {
    renameFirstIfOnlyNewSpreadsheet: true,
  });
}

function colName(n) {
  let s = "";
  while (n > 0) {
    const m = (n - 1) % 26;
    s = String.fromCharCode(65 + m) + s;
    n = Math.floor((n - 1) / 26);
  }
  return s;
}

function rangeAddress(startCol, startRow, colCount, rowCount) {
  return `${colName(startCol)}${startRow}:${colName(startCol + colCount - 1)}${startRow + rowCount - 1}`;
}

function writeTable(sheet, startCell, headers, rows) {
  const match = startCell.match(/^([A-Z]+)(\d+)$/);
  const startCol = [...match[1]].reduce((acc, ch) => acc * 26 + ch.charCodeAt(0) - 64, 0);
  const startRow = Number(match[2]);
  const data = [headers, ...rows];
  sheet.getRange(rangeAddress(startCol, startRow, headers.length, data.length)).values = data;
  return { startCol, startRow, endCol: startCol + headers.length - 1, endRow: startRow + data.length - 1 };
}

function styleHeader(range) {
  range.format = {
    fill: "#17365D",
    font: { bold: true, color: "#FFFFFF" },
    horizontalAlignment: "center",
    verticalAlignment: "center",
    wrapText: true,
  };
}

function styleBody(range) {
  range.format = {
    font: { name: "Arial", size: 10, color: "#111827" },
    borders: { preset: "all", style: "thin", color: "#D1D5DB" },
    verticalAlignment: "center",
    wrapText: true,
  };
}

function pct(value) {
  if (value === null || value === undefined || Number.isNaN(value)) return "";
  return value;
}

const summarySheet = getSheet("汇总");
summarySheet.getRange("A1:T1").values = [["4月NPS中立评分主观语义分析"]];
summarySheet.getRange("A1:T1").merge();
summarySheet.getRange("A1:T1").format = {
  fill: "#0F172A",
  font: { bold: true, color: "#FFFFFF", size: 16 },
  horizontalAlignment: "center",
  verticalAlignment: "center",
};

const summaryHeaders = [
  "题项组",
  "评分项",
  "有效评分样本n",
  "中立人数(7-8)",
  "7分人数",
  "8分人数",
  "中立占比",
  "中立时主观题为空数",
  "中立时主观题为空占比",
  "语义分析样本数(中立且非空)",
  "主观语义贬损数",
  "主观语义中立数",
  "主观语义推荐数",
  "主观语义贬损占非空",
  "主观语义中立占非空",
  "主观语义推荐占非空",
  "非空但无有效情绪信息数",
  "对应主观题",
  "主观题口径",
  "分析备注",
];
const summaryRows = payload.summary.map((r) => [
  r["题项组"],
  r["评分项"],
  r["有效评分样本n"],
  r["中立人数(7-8)"],
  r["7分人数"],
  r["8分人数"],
  pct(r["中立占比"]),
  r["中立时主观题为空数"],
  pct(r["中立时主观题为空占比"]),
  r["语义分析样本数(中立且非空)"],
  r["主观语义贬损数"],
  r["主观语义中立数"],
  r["主观语义推荐数"],
  pct(r["主观语义贬损占非空"]),
  pct(r["主观语义中立占非空"]),
  pct(r["主观语义推荐占非空"]),
  r["非空但无有效情绪信息数"],
  r["对应主观题"],
  r["主观题口径"],
  r["分析备注"],
]);
writeTable(summarySheet, "A3", summaryHeaders, summaryRows);
styleHeader(summarySheet.getRange("A3:T3"));
styleBody(summarySheet.getRange(`A3:T${summaryRows.length + 3}`));
summarySheet.getRange(`G4:G${summaryRows.length + 3}`).format.numberFormat = "0.0%";
summarySheet.getRange(`I4:I${summaryRows.length + 3}`).format.numberFormat = "0.0%";
summarySheet.getRange(`N4:P${summaryRows.length + 3}`).format.numberFormat = "0.0%";
summarySheet.getRange("A:A").format.columnWidthPx = 110;
summarySheet.getRange("B:B").format.columnWidthPx = 240;
summarySheet.getRange("C:Q").format.columnWidthPx = 92;
summarySheet.getRange("R:T").format.columnWidthPx = 260;
summarySheet.freezePanes.freezeRows(3);
summarySheet.freezePanes.freezeColumns(2);
summarySheet.getRange(`N4:N${summaryRows.length + 3}`).conditionalFormats.add("colorScale", {
  criteria: [
    { type: "lowestValue", color: "#DCFCE7" },
    { type: "percentile", value: 50, color: "#FEF3C7" },
    { type: "highestValue", color: "#FCA5A5" },
  ],
});

const detailSheet = getSheet("中立明细");
const detailHeaders = [
  "题项组",
  "评分项",
  "样本行号(Excel数据行)",
  "问卷下发ID",
  "中立评分",
  "主观题是否为空",
  "语义分类",
  "分类依据",
  "主观回答合并文本",
  "对应主观题",
  "主观题口径",
  "车型",
  "大区",
  "提交时间",
];
const detailRows = payload.detail.map((r) => detailHeaders.map((h) => r[h] ?? ""));
writeTable(detailSheet, "A1", detailHeaders, detailRows);
styleHeader(detailSheet.getRange("A1:N1"));
styleBody(detailSheet.getRange(`A1:N${detailRows.length + 1}`));
detailSheet.getRange("A:A").format.columnWidthPx = 105;
detailSheet.getRange("B:B").format.columnWidthPx = 230;
detailSheet.getRange("C:H").format.columnWidthPx = 105;
detailSheet.getRange("I:I").format.columnWidthPx = 430;
detailSheet.getRange("J:K").format.columnWidthPx = 260;
detailSheet.getRange("L:N").format.columnWidthPx = 115;
detailSheet.freezePanes.freezeRows(1);
detailSheet.freezePanes.freezeColumns(2);

const methodSheet = getSheet("口径说明");
methodSheet.getRange("A1:D1").values = [["分析口径说明"]];
methodSheet.getRange("A1:D1").merge();
methodSheet.getRange("A1:D1").format = {
  fill: "#0F172A",
  font: { bold: true, color: "#FFFFFF", size: 14 },
  horizontalAlignment: "center",
};
const methodRows = [
  ["中立定义", payload.neutral_definition, "", ""],
  ["主观题为空", "对应主观题单元格为空或全部对应开放题为空。非空但填写“无/没有/其他请备注”等，计入语义中立，并在“非空但无有效情绪信息数”中单列。", "", ""],
  ["语义分类", payload.semantic_method, "", ""],
  ["产品体验口径", "原问卷没有直接的“产品体验主观开放题”，本分析使用8个产品子维度的不满意开放题合并作为代理，因此该项偏向捕捉负向问题。", "", ""],
  ["解读提醒", "产品子维度开放题题干为“哪些方面让您不满意”，所以中立评分下的非空回答天然偏负。该结果应理解为“7-8分中仍有负向主观反馈”，而不是总体情绪分布。", "", ""],
  ["输出文件", outputPath, "", ""],
  ["源文件", payload.source, "", ""],
];
writeTable(methodSheet, "A3", ["项目", "说明", "", ""], methodRows);
styleHeader(methodSheet.getRange("A3:D3"));
styleBody(methodSheet.getRange("A3:D10"));
methodSheet.getRange("A:A").format.columnWidthPx = 140;
methodSheet.getRange("B:D").format.columnWidthPx = 310;
methodSheet.getRange("B:D").format.wrapText = true;

await fs.mkdir(outputDir, { recursive: true });

const inspect = await workbook.inspect({
  kind: "table",
  range: "汇总!A3:P18",
  include: "values",
  tableMaxRows: 20,
  tableMaxCols: 16,
});
console.log(inspect.ndjson);

const errors = await workbook.inspect({
  kind: "match",
  searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A",
  options: { useRegex: true, maxResults: 300 },
  summary: "final formula error scan",
});
console.log(errors.ndjson);

for (const sheetName of ["汇总", "中立明细", "口径说明"]) {
  await workbook.render({ sheetName, range: sheetName === "中立明细" ? "A1:N25" : undefined, scale: 1.25 });
}

const output = await SpreadsheetFile.exportXlsx(workbook);
await output.save(outputPath);
const input = await FileBlob.load(outputPath);
await SpreadsheetFile.importXlsx(input);
console.log(outputPath);
