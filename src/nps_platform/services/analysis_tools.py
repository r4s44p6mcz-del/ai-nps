from __future__ import annotations

from nps_platform.schemas.workbench import AnalysisTool, ChoiceSummary, TextSummary


def available_tools(
    *,
    has_score: bool,
    choices: list[ChoiceSummary],
    texts: TextSummary,
) -> list[AnalysisTool]:
    has_choice = bool(choices)
    has_any_evidence = has_score or has_choice or texts.count > 0
    return [
        AnalysisTool(
            tool_key="metric",
            display_name="Metric",
            available=has_score,
            reason="score answers available" if has_score else "no score answers",
        ),
        AnalysisTool(
            tool_key="path",
            display_name="Path",
            available=True,
            reason="node state is available",
        ),
        AnalysisTool(
            tool_key="segment",
            display_name="Segment",
            available=has_score or has_choice,
            reason="score or choice facts available" if has_score or has_choice else "no analyzable facts",
        ),
        AnalysisTool(
            tool_key="driver",
            display_name="Driver",
            available=has_score,
            reason="score answers can be compared with overall recommendation"
            if has_score
            else "no score answers",
        ),
        AnalysisTool(
            tool_key="text_semantic",
            display_name="Text Semantic",
            available=texts.count > 0,
            reason="open text answers available" if texts.count > 0 else "no open text answers",
        ),
        AnalysisTool(
            tool_key="evidence_synthesis",
            display_name="Evidence Synthesis",
            available=has_any_evidence,
            reason="at least one evidence source is available"
            if has_any_evidence
            else "no evidence source is available",
        ),
    ]
