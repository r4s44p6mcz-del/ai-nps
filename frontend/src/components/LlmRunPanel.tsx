import type { HarnessInfo } from "../api";

export function LlmRunPanel({
  info,
  llm,
}: {
  info?: HarnessInfo;
  llm?: Record<string, unknown>;
}) {
  const itemCount = Array.isArray(llm?.items) ? llm.items.length : 0;

  return (
    <section className="panel" id="model-transparency">
      <div className="panelHeader">
        <h2>模型运行透明度</h2>
        <span>{info?.default_provider ?? "fake"}</span>
      </div>
      <p className="leadText">{info?.llm_unit ?? "月份 × sheet/问卷版本 × 主观题 × 可选分群"}</p>
      <div className="runMeta llmMeta">
        <span>解析条目</span>
        <strong>{itemCount}</strong>
        <span>模型</span>
        <strong>{info?.model_name ?? "-"}</strong>
        <span>Key</span>
        <strong>{info?.api_key_configured ? "已配置" : "未配置"}</strong>
        <span>并发 / 批量</span>
        <strong>
          {info ? `${info.max_concurrency} / ${info.batch_size}` : "-"}
        </strong>
      </div>
      <div className="tagList">
        {(info?.transparent_fields ?? []).map((field) => (
          <span key={field}>{field}</span>
        ))}
      </div>
    </section>
  );
}
