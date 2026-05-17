import type { AnalysisObjectSummary, StructureGap } from "../../types/workbench";

type ObjectContextBarProps = {
  month: string;
  selectedObject: AnalysisObjectSummary | null;
  boards: AnalysisObjectSummary[];
  directCount: number;
  relatedCount: number;
  gaps: StructureGap[];
  onSelectBoard: (object: AnalysisObjectSummary) => void;
};

export function ObjectContextBar({
  month,
  selectedObject,
  boards,
  directCount,
  relatedCount,
  gaps,
  onSelectBoard,
}: ObjectContextBarProps) {
  return (
    <section className="object-context-bar" aria-label="分析对象上下文">
      <div className="object-context-bar__main">
        <span>月份 {month || "-"}</span>
        <strong>{selectedObject?.display_name ?? "选择一个板块"}</strong>
        <small>{selectedObject?.survey_path.join(" > ") ?? "从月度驾驶舱进入板块分析"}</small>
      </div>
      <div className="object-context-bar__stats">
        <span>触达 {formatInteger(selectedObject?.reached_count)}</span>
        <span>作答 {formatInteger(selectedObject?.answered_count)}</span>
        <span>直属 {formatInteger(directCount)}</span>
        <span>关联 {formatInteger(relatedCount)}</span>
        <span>缺口 {formatInteger(gaps.length)}</span>
      </div>
      <label className="object-context-bar__switch">
        <span>同级板块</span>
        <select
          value={selectedObject?.object_id ?? ""}
          onChange={(event) => {
            const board = boards.find((item) => item.object_id === event.target.value);
            if (board) onSelectBoard(board);
          }}
        >
          <option value="" disabled>
            选择板块
          </option>
          {boards.map((board) => (
            <option key={board.object_id} value={board.object_id}>
              {board.display_name}
            </option>
          ))}
        </select>
      </label>
    </section>
  );
}

function formatInteger(value: unknown) {
  return typeof value === "number" && Number.isFinite(value)
    ? new Intl.NumberFormat("zh-CN").format(value)
    : "-";
}
