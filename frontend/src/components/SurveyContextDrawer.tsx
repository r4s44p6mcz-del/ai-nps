import { useMemo, useState } from "react";
import ReactFlow, { Background, Controls, type Edge, type Node } from "reactflow";
import "reactflow/dist/style.css";
import type { SurveyContextResponse } from "../types/workbench";
import { Drawer } from "./ui/Drawer";
import { Tabs } from "./ui/Tabs";

type SurveyContextDrawerProps = {
  open: boolean;
  onClose: () => void;
  context: SurveyContextResponse | null;
  month: string;
};

type SurveyContextTab = "original" | "graph" | "history";

export function SurveyContextDrawer({
  open,
  onClose,
  context,
  month,
}: SurveyContextDrawerProps) {
  const [tab, setTab] = useState<SurveyContextTab>("original");

  const graph = useMemo(() => buildFlowGraph(context), [context]);

  return (
    <Drawer open={open} title="问卷上下文" onClose={onClose}>
      <div className="nps-survey-context">
        <div className="nps-drawer-summary">
          <span>月份</span>
          <strong>{month || "-"}</strong>
          <span>问卷节点</span>
          <strong>{formatInteger(context?.graph.nodes.length)}</strong>
          <span>跳转关系</span>
          <strong>{formatInteger(context?.graph.edges.length)}</strong>
        </div>

        <Tabs
          value={tab}
          onChange={(value) => setTab(value as SurveyContextTab)}
          ariaLabel="问卷上下文视图"
          idPrefix="survey-context-tab"
          items={[
            { key: "original", label: "原始呈现" },
            { key: "graph", label: "跳转路径" },
            { key: "history", label: "变迁历史" },
          ]}
        />

        {tab === "original" ? <OriginalSections context={context} /> : null}
        {tab === "graph" ? <PathGraph nodes={graph.nodes} edges={graph.edges} /> : null}
        {tab === "history" ? <ChangeHistory context={context} /> : null}
      </div>
    </Drawer>
  );
}

function OriginalSections({ context }: { context: SurveyContextResponse | null }) {
  if (!context) {
    return <EmptyBlock title="暂无问卷上下文" text="当前月份的问卷结构还未加载或接口暂不可用。" />;
  }

  if (!context.original_sections.length) {
    return <EmptyBlock title="暂无原始问卷结构" text="该月份没有返回 section / question 层级。" />;
  }

  return (
    <div className="nps-survey-sections">
      {context.original_sections.map((section) => (
        <section key={section.section_key} className="nps-survey-section">
          <div className="nps-survey-section__head">
            <div>
              <p className="eyebrow">{section.section_key}</p>
              <h3>{section.display_name}</h3>
            </div>
            <span>{formatInteger(section.questions.length)} 题</span>
          </div>

          <div className="nps-question-stack">
            {section.questions.map((question) => (
              <article key={question.question_id} className="nps-question-card">
                <div className="nps-question-card__main">
                  <strong>{question.display_name}</strong>
                  <div className="nps-meta-line">
                    <span>{question.question_type || "-"}</span>
                    <span>触达 {formatInteger(question.reached_count)}</span>
                    <span>{question.question_id}</span>
                  </div>
                </div>

                <PathLine path={question.survey_path} />

                {question.options.length ? (
                  <div className="nps-option-list" aria-label="选项">
                    {question.options.map((option) => (
                      <span key={option}>{option}</span>
                    ))}
                  </div>
                ) : (
                  <p className="nps-muted-line">无固定选项</p>
                )}
              </article>
            ))}
          </div>
        </section>
      ))}
    </div>
  );
}

function PathGraph({ nodes, edges }: { nodes: Node[]; edges: Edge[] }) {
  if (!nodes.length) {
    return <EmptyBlock title="暂无跳转路径" text="当前月份没有返回可视化问卷节点。" />;
  }

  return (
    <div className="nps-survey-graph-wrap">
      <ReactFlow nodes={nodes} edges={edges} fitView minZoom={0.18} maxZoom={1.2}>
        <Background />
        <Controls />
      </ReactFlow>
    </div>
  );
}

function ChangeHistory({ context }: { context: SurveyContextResponse | null }) {
  const history = context?.change_history ?? [];

  if (!history.length) {
    return <EmptyBlock title="暂无变迁历史" text="该月份未返回问卷结构变更记录。" />;
  }

  return (
    <div className="nps-change-list">
      {history.map((change, index) => (
        <article
          key={`${change.change_type}-${change.source_question_id ?? "source"}-${change.target_question_id ?? "target"}-${index}`}
          className="nps-change-card"
        >
          <div>
            <span className="nps-change-type">{change.change_type}</span>
            <strong>{change.summary}</strong>
          </div>
          <dl>
            <dt>来源题</dt>
            <dd>{change.source_question_id ?? "-"}</dd>
            <dt>目标题</dt>
            <dd>{change.target_question_id ?? "-"}</dd>
            <dt>置信度</dt>
            <dd>{formatPercent(change.confidence)}</dd>
          </dl>
        </article>
      ))}
    </div>
  );
}

function PathLine({ path }: { path: string[] }) {
  if (!path.length) return <p className="nps-muted-line">未标注 survey_path</p>;

  return (
    <div className="nps-path-line" aria-label="问卷路径">
      {path.map((segment, index) => (
        <span key={`${segment}-${index}`}>{segment}</span>
      ))}
    </div>
  );
}

function EmptyBlock({ title, text }: { title: string; text: string }) {
  return (
    <div className="empty-state nps-drawer-empty">
      <strong>{title}</strong>
      <span>{text}</span>
    </div>
  );
}

function buildFlowGraph(context: SurveyContextResponse | null) {
  const nodes: Node[] = (context?.graph.nodes ?? []).map((node, index) => {
    const column = index % 4;
    const row = Math.floor(index / 4);

    return {
      id: node.id,
      data: {
        label: (
          <div className="nps-flow-node">
            <strong>{node.label}</strong>
            <small>{node.business_domain || node.analysis_level || "-"}</small>
          </div>
        ),
      },
      position: { x: column * 260, y: row * 128 },
      type: "default",
    };
  });

  const edges: Edge[] = (context?.graph.edges ?? []).map((edge, index) => ({
    id: `${edge.source}-${edge.target}-${index}`,
    source: edge.source,
    target: edge.target,
    label: edge.label || undefined,
    animated: false,
  }));

  return { nodes, edges };
}

function formatInteger(value: unknown) {
  return typeof value === "number" && Number.isFinite(value)
    ? new Intl.NumberFormat("zh-CN").format(value)
    : "-";
}

function formatPercent(value: unknown) {
  return typeof value === "number" && Number.isFinite(value)
    ? `${Math.round(value * 100)}%`
    : "-";
}
