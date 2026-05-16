import ReactFlow, { Background, Controls, Edge, MarkerType, Node } from "reactflow";
import "reactflow/dist/style.css";
import type { SurveyTreeResponse } from "../types/workbench";

type SurveyTreePanelProps = {
  tree?: SurveyTreeResponse;
  selectedQuestionId?: string;
  onSelectQuestion: (questionId: string) => void;
};

export function SurveyTreePanel({ tree, selectedQuestionId, onSelectQuestion }: SurveyTreePanelProps) {
  const moduleOrder = Array.from(new Set((tree?.nodes ?? []).map((node) => node.module)));
  const moduleOffsets = new Map<string, number>();

  const nodes: Node[] = (tree?.nodes ?? []).map((question) => {
    const moduleIndex = Math.max(0, moduleOrder.indexOf(question.module));
    const localIndex = moduleOffsets.get(question.module) ?? 0;
    moduleOffsets.set(question.module, localIndex + 1);

    return {
      id: question.question_id,
      type: "default",
      className: question.question_id === selectedQuestionId ? "selectedSurveyNode" : "surveyNode",
      data: {
        label: (
          <div className="surveyNodeLabel">
            <strong>{question.display_name}</strong>
            <small>{question.module}</small>
          </div>
        ),
      },
      position: {
        x: moduleIndex * 300,
        y: localIndex * 104,
      },
    };
  });

  const edges: Edge[] = (tree?.edges ?? []).map((edge) => ({
    id: `${edge.source_question_id}-${edge.target_question_id}`,
    source: edge.source_question_id,
    target: edge.target_question_id,
    label: edge.label,
    animated: edge.label.includes("选择"),
    markerEnd: { type: MarkerType.ArrowClosed },
    style: { stroke: "#516173" },
    labelStyle: { fill: "#344256", fontWeight: 700 },
  }));

  return (
    <section className="panel surveyTreePanel" id="survey-tree">
      <div className="panelHeader">
        <div>
          <p className="eyebrow">问卷结构</p>
          <h2>条件分支与递进链路</h2>
        </div>
        <span>{edges.length} 条显式关系</span>
      </div>
      <div className="surveyTreeCanvas">
        <ReactFlow
          nodes={nodes}
          edges={edges}
          fitView
          minZoom={0.2}
          onNodeClick={(_, node) => onSelectQuestion(node.id)}
        >
          <Background color="#dbe3ec" gap={16} />
          <Controls showInteractive={false} />
        </ReactFlow>
      </div>
    </section>
  );
}
