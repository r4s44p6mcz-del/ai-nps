import fs from "node:fs/promises";
import { FileBlob, SpreadsheetFile, Workbook } from "@oai/artifact-tool";

const dataPath = "/Users/yr/ai/nps/outputs/nps_confidence/nps_confidence_data.json";
const outputDir = "/Users/yr/ai/nps/outputs/nps_confidence";
const outputPath = `${outputDir}/NPS—VOC -4月 - PNPS_置信区间分析.xlsx`;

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
  const endCol = startCol + colCount - 1;
  const endRow = startRow + rowCount - 1;
  return `${colName(startCol)}${startRow}:${colName(endCol)}${endRow}`;
}

function writeTable(sheet, startCell, headers, rows) {
  const data = [headers, ...rows];
  const match = startCell.match(/^([A-Z]+)(\d+)$/);
  const startColLetters = match[1];
  const startRow = Number(match[2]);
  const startCol = [...startColLetters].reduce((acc, ch) => acc * 26 + ch.charCodeAt(0) - 64, 0);
  sheet.getRange(rangeAddress(startCol, startRow, headers.length, data.length)).values = data;
  return {
    startRow,
    startCol,
    endRow: startRow + data.length - 1,
    endCol: startCol + headers.length - 1,
  };
}

function styleHeader(sheet, address) {
  const range = sheet.getRange(address);
  range.format = {
    fill: "#1F4E78",
    font: { bold: true, color: "#FFFFFF" },
    horizontalAlignment: "center",
    verticalAlignment: "center",
    wrapText: true,
  };
}

function styleBody(sheet, address) {
  const range = sheet.getRange(address);
  range.format = {
    font: { name: "Arial", size: 10, color: "#111827" },
    borders: { preset: "all", style: "thin", color: "#D1D5DB" },
    verticalAlignment: "center",
    wrapText: true,
  };
}

function pct(value) {
  return `${(value * 100).toFixed(1)}%`;
}

function npsText(row) {
  return `${row["NPS"].toFixed(1)} [${row["NPS 95%CI下限"].toFixed(1)}, ${row["NPS 95%CI上限"].toFixed(1)}]`;
}

const summary = getSheet("执行摘要");
summary.getRange("A1:H1").values = [["4月NPS调研置信区间分析"]];
summary.getRange("A1:H1").format = {
  fill: "#17365D",
  font: { bold: true, color: "#FFFFFF", size: 16 },
  horizontalAlignment: "center",
  verticalAlignment: "center",
};
summary.getRange("A1:H1").merge();

const overall = payload.overall;
const kpis = [
  ["源数据", "4月总体"],
  ["有效问卷", payload.respondents],
  ["纳入评分题项", payload.metrics.length],
  ["置信水平", payload.confidence_level],
  ["整体推荐意愿NPS", npsText(overall)],
  ["整体NPS误差范围", `±${overall["NPS误差范围±"].toFixed(1)}分`],
  ["整体Promoter占比", pct(overall["Promoter占比"])],
  ["整体Detractor占比", pct(overall["Detractor占比"])],
];
writeTable(summary, "A3", ["指标", "结果"], kpis);
styleHeader(summary, "A3:B3");
styleBody(summary, "A3:B11");

summary.getRange("D3:H3").values = [["NPS最低的5个题项"]];
summary.getRange("D3:H3").merge();
styleHeader(summary, "D3:H3");
const weakRows = payload.weakest.map((r) => [
  r["题项组"],
  r["题项"],
  r["有效样本n"],
  Number(r["NPS"].toFixed(1)),
  `${r["NPS 95%CI下限"].toFixed(1)} ~ ${r["NPS 95%CI上限"].toFixed(1)}`,
]);
writeTable(summary, "D4", ["题项组", "题项", "n", "NPS", "95%CI"], weakRows);
styleHeader(summary, "D4:H4");
styleBody(summary, "D4:H9");

summary.getRange("D12:H12").values = [["NPS最高的5个题项"]];
summary.getRange("D12:H12").merge();
styleHeader(summary, "D12:H12");
const strongRows = payload.strongest.map((r) => [
  r["题项组"],
  r["题项"],
  r["有效样本n"],
  Number(r["NPS"].toFixed(1)),
  `${r["NPS 95%CI下限"].toFixed(1)} ~ ${r["NPS 95%CI上限"].toFixed(1)}`,
]);
writeTable(summary, "D13", ["题项组", "题项", "n", "NPS", "95%CI"], strongRows);
styleHeader(summary, "D13:H13");
styleBody(summary, "D13:H18");

summary.getRange("A13:B18").values = [
  ["解读口径", "NPS = Promoter(9-10)占比 - Detractor(0-6)占比。"],
  ["置信区间", "使用多项分布差值标准误；本表按95%置信水平输出。"],
  ["稳定性", "n<200或误差范围较大时，跨月/跨车型对比需谨慎。"],
  ["注意", "售后服务（维保环节）仅统计进店维保用户，样本量为140。"],
  ["建议", "对比不同月份或车型时，优先看置信区间是否明显分离。"],
  ["来源", payload.source],
];
styleBody(summary, "A13:B18");
summary.getRange("A13:A18").format.fill = "#EAF2F8";
summary.getRange("A13:A18").format.font = { bold: true, color: "#17365D" };
summary.getRange("B18").format.wrapText = true;
summary.getRange("A:A").format.columnWidthPx = 145;
summary.getRange("B:B").format.columnWidthPx = 360;
summary.getRange("D:D").format.columnWidthPx = 105;
summary.getRange("E:E").format.columnWidthPx = 220;
summary.getRange("F:H").format.columnWidthPx = 95;

const metrics = getSheet("NPS置信区间");
const scoreHeaders = [
  "题项组",
  "题项",
  "有效样本n",
  "Promoter人数",
  "Passive人数",
  "Detractor人数",
  "Promoter占比",
  "Passive占比",
  "Detractor占比",
  "NPS",
  "NPS SE",
  "NPS 95%CI下限",
  "NPS 95%CI上限",
  "NPS误差±",
  "平均分",
  "平均分95%CI下限",
  "平均分95%CI上限",
  "稳定性判断",
  "0",
  "1",
  "2",
  "3",
  "4",
  "5",
  "6",
  "7",
  "8",
  "9",
  "10",
];
const metricRows = payload.metrics.map((r) => [
  r["题项组"],
  r["题项"],
  null,
  null,
  null,
  null,
  null,
  null,
  null,
  null,
  null,
  null,
  null,
  null,
  null,
  null,
  null,
  r["稳定性判断"],
  ...Array.from({ length: 11 }, (_, i) => payload.distribution.find((d) => d["题项"] === r["题项"])[String(i)]),
]);
writeTable(metrics, "A1", scoreHeaders, metricRows);
styleHeader(metrics, "A1:AC1");
styleBody(metrics, `A1:AC${metricRows.length + 1}`);

const formulaRows = metricRows.length;
const formulas = [];
for (let i = 2; i <= formulaRows + 1; i++) {
  formulas.push([
    `=SUM(S${i}:AC${i})`,
    `=AB${i}+AC${i}`,
    `=Z${i}+AA${i}`,
    `=SUM(S${i}:Y${i})`,
    `=D${i}/C${i}`,
    `=E${i}/C${i}`,
    `=F${i}/C${i}`,
    `=(G${i}-I${i})*100`,
    `=SQRT((G${i}*(1-G${i})+I${i}*(1-I${i})+2*G${i}*I${i})/C${i})*100`,
    `=MAX(-100,J${i}-1.96*K${i})`,
    `=MIN(100,J${i}+1.96*K${i})`,
    `=1.96*K${i}`,
    `=SUMPRODUCT(S${i}:AC${i},$S$1:$AC$1)/C${i}`,
    `=O${i}-1.96*SQRT(SUMPRODUCT(S${i}:AC${i},($S$1:$AC$1-O${i})^2)/(C${i}-1))/SQRT(C${i})`,
    `=O${i}+1.96*SQRT(SUMPRODUCT(S${i}:AC${i},($S$1:$AC$1-O${i})^2)/(C${i}-1))/SQRT(C${i})`,
  ]);
}
metrics.getRange(`C2:Q${formulaRows + 1}`).formulas = formulas;
metrics.getRange(`G2:I${formulaRows + 1}`).format.numberFormat = "0.0%";
metrics.getRange(`J2:N${formulaRows + 1}`).format.numberFormat = "0.0";
metrics.getRange(`O2:Q${formulaRows + 1}`).format.numberFormat = "0.00";
metrics.getRange(`C2:F${formulaRows + 1}`).format.numberFormat = "0";
metrics.getRange(`S2:AC${formulaRows + 1}`).format.numberFormat = "0";
metrics.getRange("A:A").format.columnWidthPx = 115;
metrics.getRange("B:B").format.columnWidthPx = 260;
metrics.getRange("C:R").format.columnWidthPx = 105;
metrics.getRange("S:AC").format.columnWidthPx = 44;
metrics.freezePanes.freezeRows(1);
metrics.freezePanes.freezeColumns(2);
metrics.getRange(`J2:J${formulaRows + 1}`).conditionalFormats.add("colorScale", {
  criteria: [
    { type: "lowestValue", color: "#FCA5A5" },
    { type: "percentile", value: 50, color: "#FEF3C7" },
    { type: "highestValue", color: "#BBF7D0" },
  ],
});
metrics.getRange(`N2:N${formulaRows + 1}`).conditionalFormats.add("colorScale", {
  criteria: [
    { type: "lowestValue", color: "#BBF7D0" },
    { type: "percentile", value: 50, color: "#FEF3C7" },
    { type: "highestValue", color: "#FCA5A5" },
  ],
});

const dist = getSheet("评分分布");
const distHeaders = ["题项组", "题项", ...Array.from({ length: 11 }, (_, i) => String(i))];
const distRows = payload.distribution.map((d) => [
  d["题项组"],
  d["题项"],
  ...Array.from({ length: 11 }, (_, i) => d[String(i)]),
]);
writeTable(dist, "A1", distHeaders, distRows);
styleHeader(dist, "A1:M1");
styleBody(dist, `A1:M${distRows.length + 1}`);
dist.getRange("A:A").format.columnWidthPx = 120;
dist.getRange("B:B").format.columnWidthPx = 260;
dist.getRange("C:M").format.columnWidthPx = 58;
dist.freezePanes.freezeRows(1);
dist.freezePanes.freezeColumns(2);

const method = getSheet("方法说明");
method.getRange("A1:D1").values = [["计算口径与公式"]];
method.getRange("A1:D1").merge();
method.getRange("A1:D1").format = {
  fill: "#17365D",
  font: { bold: true, color: "#FFFFFF", size: 14 },
  horizontalAlignment: "center",
};
const methodRows = [
  ["对象", "4月总体 sheet 中的15个0-10评分题项", "", ""],
  ["Promoter", "评分9-10", "", ""],
  ["Passive", "评分7-8", "", ""],
  ["Detractor", "评分0-6", "", ""],
  ["NPS", "Promoter占比 - Detractor占比，输出为百分点", "", ""],
  ["NPS SE", "sqrt((pP*(1-pP)+pD*(1-pD)+2*pP*pD)/n)", "", ""],
  ["NPS 95%CI", "NPS ± 1.96 * SE", "", ""],
  ["比例CI", "Promoter/Passive/Detractor单独比例使用Wilson区间在JSON底稿中保留；主表聚焦NPS区间。", "", ""],
  ["均值CI", "平均分 ± 1.96 * 标准差 / sqrt(n)", "", ""],
  ["稳定性判断", "n<200标为低；否则按NPS误差范围：≤5高，≤10中，>10低。", "", ""],
  ["注意事项", "本表是抽样误差口径，不处理无应答偏差、抽样权重或题项分支带来的选择偏差。", "", ""],
];
writeTable(method, "A3", ["项目", "说明", "", ""], methodRows);
styleHeader(method, "A3:D3");
styleBody(method, "A3:D14");
method.getRange("A:A").format.columnWidthPx = 125;
method.getRange("B:D").format.columnWidthPx = 285;
method.getRange("B:D").format.wrapText = true;

await fs.mkdir(outputDir, { recursive: true });

const inspect = await workbook.inspect({
  kind: "table",
  range: "NPS置信区间!A1:R16",
  include: "values,formulas",
  tableMaxRows: 20,
  tableMaxCols: 18,
});
console.log(inspect.ndjson);

const errors = await workbook.inspect({
  kind: "match",
  searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A",
  options: { useRegex: true, maxResults: 300 },
  summary: "final formula error scan",
});
console.log(errors.ndjson);

for (const sheetName of ["执行摘要", "NPS置信区间", "评分分布", "方法说明"]) {
  await workbook.render({ sheetName, range: sheetName === "NPS置信区间" ? "A1:R16" : undefined, scale: 1.5 });
}

const output = await SpreadsheetFile.exportXlsx(workbook);
await output.save(outputPath);

// Re-import the final file once to verify it is readable.
const input = await FileBlob.load(outputPath);
await SpreadsheetFile.importXlsx(input);

console.log(outputPath);
