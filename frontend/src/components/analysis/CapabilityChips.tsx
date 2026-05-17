import type { AnalysisObjectSummary } from "../../types/workbench";

type CapabilityChipsProps = {
  object: AnalysisObjectSummary;
  relatedCount?: number;
  gapCount?: number;
};

export function CapabilityChips({ object, relatedCount = 0, gapCount = 0 }: CapabilityChipsProps) {
  const chips = [
    object.has_score ? "评分" : null,
    object.has_choice ? "选项" : null,
    object.has_text ? "文本" : null,
    object.has_score ? "驱动" : null,
    object.has_text ? "LLM" : null,
    object.has_text ? "Harness" : null,
    relatedCount ? `关联 ${relatedCount}` : null,
    gapCount ? `待治理 ${gapCount}` : null,
  ].filter((chip): chip is string => Boolean(chip));

  return (
    <div className="capability-chips" aria-label={`${object.display_name} 可用能力`}>
      {chips.length ? chips.map((chip) => <span key={chip}>{chip}</span>) : <span>待识别</span>}
    </div>
  );
}
