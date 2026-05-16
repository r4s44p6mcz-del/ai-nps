import type { HarnessInfo } from "../api";
import type { AnswerBundleResponse, AnalysisTool } from "../types/workbench";

type HarnessDrawerProps = {
  info?: HarnessInfo;
  bundle?: AnswerBundleResponse;
  selectedTool?: AnalysisTool;
};

export function HarnessDrawer({ info, bundle, selectedTool }: HarnessDrawerProps) {
  const contextFields = [
    bundle?.scope.period_key,
    bundle?.question.module,
    bundle?.question.display_name,
    selectedTool?.display_name,
  ].filter((value): value is string => typeof value === "string" && value.length > 0);

  return (
    <section className="panel harnessDrawer" id="llm-harness">
      <div className="panelHeader">
        <div>
          <p className="eyebrow">Harness</p>
          <h2>LLM 介入透明化</h2>
        </div>
        <span>{info?.api_key_configured ? "已配置模型" : "未配置密钥"}</span>
      </div>

      <dl className="harnessGrid">
        <dt>调用单元</dt>
        <dd>{info?.llm_unit ?? "一个月 / 一个主观题"}</dd>
        <dt>模型</dt>
        <dd>{info?.model_name ?? "-"}</dd>
        <dt>Provider</dt>
        <dd>{info?.default_provider ?? "-"}</dd>
        <dt>并发</dt>
        <dd>{info ? `${info.max_concurrency} 并发 / ${info.batch_size} 批量` : "-"}</dd>
      </dl>

      <h3>当前上下文</h3>
      <div className="contextStack">
        {contextFields.length === 0 ? <span>选择问题和工具后生成可审计上下文。</span> : null}
        {contextFields.map((field) => (
          <span key={field}>{field}</span>
        ))}
      </div>

      <h3>用户可干预项</h3>
      <div className="tagList">
        {(info?.transparent_fields ?? ["prompt", "model", "temperature", "context", "concurrency"]).map((field) => (
          <span key={field}>{field}</span>
        ))}
      </div>
    </section>
  );
}
