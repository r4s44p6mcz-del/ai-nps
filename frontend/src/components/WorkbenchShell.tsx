import { ReactNode } from "react";

export function WorkbenchShell({ children }: { children: ReactNode }) {
  return (
    <div className="workbenchShell">
      <aside className="sidebar workbenchSidebar">
        <div className="brand">
          <span>NPS</span>
          Analysis OS
        </div>
        <nav aria-label="NPS 工作台导航">
          <a href="#period">月份范围</a>
          <a href="#module-question-browser">模块与问题</a>
          <a href="#survey-tree">问卷链路</a>
          <a href="#answer-bundle">答案束</a>
          <a href="#analysis-tools">分析套件</a>
          <a href="#llm-harness">LLM Harness</a>
          <a href="#evidence-set">结果评测</a>
        </nav>
      </aside>
      <main className="main workbenchMain">{children}</main>
    </div>
  );
}
