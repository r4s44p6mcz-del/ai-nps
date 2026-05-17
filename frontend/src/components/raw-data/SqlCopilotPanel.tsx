import { useState } from "react";
import type { SqlCopilotResponse } from "../../types/workbench";

type SqlCopilotPanelProps = {
  objectKey: string;
  result: SqlCopilotResponse | null;
  loading: boolean;
  error: string | null;
  onPreview: (prompt: string, scenarioKey?: string) => void;
};

const PRESET_PROMPTS = [
  { key: "object_explain", label: "解释当前数据对象能回答什么问题" },
  { key: "structure_gaps", label: "找出当前月份问卷结构缺口" },
  { key: "text_questions", label: "查询某板块下所有主观反馈题" },
  { key: "metric_source", label: "验证某个 NPS 化指标的样本来源" },
  { key: "sales_feedback", label: "生成用于查看销售服务主观反馈的只读 SQL" },
];

export function SqlCopilotPanel({
  objectKey,
  result,
  loading,
  error,
  onPreview,
}: SqlCopilotPanelProps) {
  const [prompt, setPrompt] = useState(PRESET_PROMPTS[1].label);

  return (
    <section className="sql-copilot">
      <div>
        <p className="eyebrow">SQL Copilot</p>
        <h2>只读 SQL 预览</h2>
        <span>{objectKey}</span>
      </div>

      <div className="sql-copilot__presets" aria-label="预置提示词">
        {PRESET_PROMPTS.map((item) => (
          <button
            key={item.key}
            type="button"
            onClick={() => {
              setPrompt(item.label);
              onPreview(item.label, item.key);
            }}
          >
            {item.label}
          </button>
        ))}
      </div>

      <label className="sql-copilot__composer">
        <span>你的查询意图</span>
        <textarea value={prompt} onChange={(event) => setPrompt(event.target.value)} rows={4} />
        <button type="button" onClick={() => onPreview(prompt)}>
          {loading ? "生成中..." : "生成 SQL"}
        </button>
      </label>

      {error ? <div className="notice error">{error}</div> : null}

      {result ? (
        <div className="sql-copilot__messages">
          <div className={`sql-safety ${result.safety.allowed ? "is-allowed" : "is-blocked"}`}>
            {result.safety.allowed ? "安全校验通过" : "安全校验未通过"}
          </div>
          <p>{result.explanation}</p>
          <pre className="sql-code-block">
            <code>{result.safety.normalized_sql || result.generated_sql}</code>
          </pre>
          <dl>
            <div>
              <dt>对象</dt>
              <dd>{result.used_objects.join(" / ")}</dd>
            </div>
            <div>
              <dt>过滤</dt>
              <dd>{result.filters.join(" / ")}</dd>
            </div>
          </dl>
          {result.warnings.map((warning) => (
            <small key={warning}>{warning}</small>
          ))}
        </div>
      ) : null}
    </section>
  );
}
