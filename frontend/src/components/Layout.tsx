import { ReactNode } from "react";

export function Layout({ children }: { children: ReactNode }) {
  return (
    <div className="appShell">
      <aside className="sidebar">
        <div className="brand">NPS Workbench</div>
        <nav aria-label="工作台导航">
          <a href="#period">月份</a>
          <a href="#survey-path">问卷路径</a>
          <a href="#node-analysis">问题节点</a>
          <a href="#evidence-matrix">证据矩阵</a>
          <a href="#issue-card">问题卡片</a>
          <a href="#llm-harness">LLM Harness</a>
        </nav>
      </aside>
      <main className="main">{children}</main>
    </div>
  );
}
