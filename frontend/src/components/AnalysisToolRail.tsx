import type { AnalysisTool } from "../types/workbench";

type AnalysisToolRailProps = {
  tools?: AnalysisTool[];
  selectedToolKey?: string;
  onSelectTool: (toolKey: string) => void;
};

export function AnalysisToolRail({ tools = [], selectedToolKey, onSelectTool }: AnalysisToolRailProps) {
  return (
    <section className="panel toolRail" id="analysis-tools">
      <div className="panelHeader">
        <div>
          <p className="eyebrow">分析套件</p>
          <h2>随问题自动启用</h2>
        </div>
        <span>{tools.filter((tool) => tool.available).length} 可用</span>
      </div>
      <div className="toolList">
        {tools.length === 0 ? <p className="emptyText">选择问题后判断可用工具。</p> : null}
        {tools.map((tool) => (
          <button
            type="button"
            key={tool.tool_key}
            className={tool.tool_key === selectedToolKey ? "toolItem isActive" : "toolItem"}
            disabled={!tool.available}
            onClick={() => onSelectTool(tool.tool_key)}
          >
            <span>
              <strong>{tool.display_name}</strong>
              <small>{tool.reason}</small>
            </span>
            <em>{tool.available ? "可运行" : "待补数据"}</em>
          </button>
        ))}
      </div>
    </section>
  );
}
