import type { ScopeSummary } from "../types/workbench";

type ScopeBarProps = {
  scopes?: ScopeSummary[];
  selectedScopeId?: string;
  onSelectScope: (scopeId: string) => void;
};

export function ScopeBar({ scopes = [], selectedScopeId, onSelectScope }: ScopeBarProps) {
  const selectedScope = scopes.find((scope) => scope.scope_id === selectedScopeId);

  return (
    <section className="scopeBar" id="period">
      <div>
        <p className="eyebrow">NPS Analysis OS</p>
        <h1>问卷管理与分析工作台</h1>
      </div>
      <div className="scopeControls">
        <label htmlFor="scope-select">分析月份</label>
        <select
          id="scope-select"
          value={selectedScopeId ?? ""}
          onChange={(event) => onSelectScope(event.target.value)}
        >
          {scopes.map((scope) => (
            <option key={scope.scope_id} value={scope.scope_id}>
              {scope.period_key}
            </option>
          ))}
        </select>
      </div>
      <div className="scopeStats" aria-label="当前范围统计">
        <span>
          <strong>{selectedScope?.response_count ?? "-"}</strong>
          样本
        </span>
        <span>
          <strong>{selectedScope?.module_count ?? "-"}</strong>
          模块
        </span>
        <span>
          <strong>{selectedScope?.question_count ?? "-"}</strong>
          问题
        </span>
      </div>
    </section>
  );
}
