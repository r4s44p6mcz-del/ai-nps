import ReactFlow, { Background, Controls, Edge, Node } from "reactflow";
import "reactflow/dist/style.css";
import type { SurveyPath } from "../api";

export function SurveyGraph({ data }: { data?: SurveyPath }) {
  const nodes: Node[] = (data?.nodes ?? []).map((node, index) => ({
    id: node.id,
    data: { label: node.label },
    position: { x: (index % 2) * 280, y: index * 90 },
    type: "default",
  }));
  const edges: Edge[] = (data?.edges ?? []).map((edge) => ({
    id: `${edge.source}-${edge.target}`,
    source: edge.source,
    target: edge.target,
    label: edge.label,
    animated: true,
  }));

  return (
    <section className="panel graphPanel" id="survey-path">
      <div className="panelHeader">
        <h2>问卷路径</h2>
        <span>{nodes.length} 节点</span>
      </div>
      <ReactFlow nodes={nodes} edges={edges} fitView>
        <Background />
        <Controls />
      </ReactFlow>
    </section>
  );
}
