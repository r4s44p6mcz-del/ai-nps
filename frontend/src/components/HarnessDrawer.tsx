import type { HarnessInfo } from "../api";
import type { ReactNode } from "react";
import type {
  AnalysisTool,
  AnswerBundleResponse,
  HarnessTraceDetail,
} from "../types/workbench";
import { Drawer } from "./ui/Drawer";

type HarnessDrawerProps = {
  open: boolean;
  onClose: () => void;
  info?: HarnessInfo;
  trace?: HarnessTraceDetail | null;
  detail?: HarnessTraceDetail | null;
  bundle?: AnswerBundleResponse | null;
  selectedTool?: AnalysisTool | null;
};

export function HarnessDrawer({
  open,
  onClose,
  info,
  trace,
  detail,
  bundle,
  selectedTool,
}: HarnessDrawerProps) {
  const activeTrace = trace ?? detail ?? null;
  const transparentFields =
    activeTrace?.transparent_fields ??
    info?.transparent_fields ??
    ["prompt", "model", "context", "raw_input", "raw_output", "parsed_output"];

  return (
    <Drawer open={open} title="Harness 透明度" onClose={onClose}>
      <div className="nps-harness-drawer">
        {!activeTrace ? (
          <div className="nps-harness-placeholder">
            <p className="eyebrow">No Task Selected</p>
            <h3>未选择模型任务</h3>
            <p>
              当前后端只提供单个 LLM task 明细接口，没有任务列表。打开具体模型节点后，
              这里会展示 prompt、模型、上下文、原始输入输出与解析结果。一月一主观题是最小调用单元。
            </p>
          </div>
        ) : null}

        <dl className="nps-harness-grid">
          <dt>调用单元</dt>
          <dd>{info?.llm_unit ?? "一个月 / 一个主观题"}</dd>
          <dt>Task ID</dt>
          <dd>{activeTrace?.task_id ?? "-"}</dd>
          <dt>Run ID</dt>
          <dd>{activeTrace?.run_id ?? "-"}</dd>
          <dt>Tool</dt>
          <dd>{activeTrace?.tool_key ?? selectedTool?.display_name ?? "-"}</dd>
          <dt>Provider</dt>
          <dd>{activeTrace?.model_provider ?? info?.default_provider ?? "-"}</dd>
          <dt>模型</dt>
          <dd>{activeTrace?.model_name ?? info?.model_name ?? "-"}</dd>
          <dt>可重跑</dt>
          <dd>{formatBoolean(activeTrace?.can_rerun)}</dd>
          <dt>输出选择</dt>
          <dd>{activeTrace?.raw_output_selection_policy ?? "-"}</dd>
          <dt>Raw outputs</dt>
          <dd>{formatInteger(activeTrace?.raw_output_count)}</dd>
        </dl>

        <HarnessSection title="当前业务上下文">
          <div className="contextStack">
            {buildContextFields(bundle, selectedTool).map((field) => (
              <span key={field}>{field}</span>
            ))}
            {!bundle && !selectedTool ? <span>等待接入具体分析对象和模型工具</span> : null}
          </div>
        </HarnessSection>

        <HarnessSection title="transparent_fields">
          <div className="tagList">
            {transparentFields.map((field) => (
              <span key={field}>{field}</span>
            ))}
          </div>
        </HarnessSection>

        <HarnessSection title="prompt">
          <JsonBlock value={activeTrace?.prompt_template ?? null} />
        </HarnessSection>

        <HarnessSection title="context">
          <JsonBlock value={activeTrace?.input_scope ?? null} />
        </HarnessSection>

        <HarnessSection title="raw_input">
          <JsonBlock value={activeTrace?.raw_input ?? null} />
        </HarnessSection>

        <HarnessSection title="raw_output">
          <JsonBlock value={activeTrace?.raw_output ?? null} />
        </HarnessSection>

        <HarnessSection title="parsed_output">
          <JsonBlock value={activeTrace?.parsed_output ?? null} />
        </HarnessSection>
      </div>
    </Drawer>
  );
}

function HarnessSection({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="nps-harness-section">
      <h3>{title}</h3>
      {children}
    </section>
  );
}

function JsonBlock({ value }: { value: unknown }) {
  if (value === null || value === undefined || value === "") {
    return <div className="nps-json-empty">-</div>;
  }

  const content = typeof value === "string" ? value : JSON.stringify(value, null, 2);
  return <pre className="nps-json-block">{content}</pre>;
}

function buildContextFields(
  bundle?: AnswerBundleResponse | null,
  selectedTool?: AnalysisTool | null,
) {
  return [
    bundle?.scope.period_key,
    bundle?.question.module,
    bundle?.question.display_name,
    selectedTool?.display_name,
  ].filter((value): value is string => typeof value === "string" && value.length > 0);
}

function formatBoolean(value: unknown) {
  if (typeof value !== "boolean") return "-";
  return value ? "是" : "否";
}

function formatInteger(value: unknown) {
  return typeof value === "number" && Number.isFinite(value)
    ? new Intl.NumberFormat("zh-CN").format(value)
    : "-";
}
