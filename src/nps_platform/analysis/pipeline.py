from __future__ import annotations

from math import isnan
from typing import Any, Iterable

from nps_platform.analysis.cooccurrence import choice_counts
from nps_platform.analysis.drivers import simple_correlation
from nps_platform.analysis.evidence import synthesize_evidence
from nps_platform.analysis.issue_cards import build_issue_card
from nps_platform.analysis.metrics import score_metrics
from nps_platform.analysis.segments import segment_mean
from nps_platform.llm.providers import FakeLlmProvider
from nps_platform.llm.semantic_tasks import build_subjective_question_task

OVERALL_RECOMMEND_COL = "综合您的整体体验，您有多大可能推荐阿维塔？"
PRODUCT_EXPERIENCE_COL = "产品体验"
PRODUCT_REASON_COL = "您选择【产品体验】的原因"
ENDURANCE_SCORE_COL = "您对“续航补能”是否满意？"
ENDURANCE_DISSATISFACTION_COL = "您认为“续航补能”哪些方面让您不满意？"

SUBJECT = "续航补能"
MODULE = "产品体验"


def _iter_records(data: Any) -> Iterable[dict[str, Any]]:
    if data is None:
        return []
    if isinstance(data, list):
        return (row for row in data if isinstance(row, dict))
    if hasattr(data, "to_dict"):
        try:
            records = data.to_dict(orient="records")
        except TypeError:
            records = data.to_dict("records")
        return (row for row in records if isinstance(row, dict))
    return []


def _column_values(data: Any, column_name: str) -> list[Any]:
    return [row.get(column_name) for row in _iter_records(data)]


def _text_values(data: Any, column_name: str) -> list[str]:
    texts: list[str] = []
    for value in _column_values(data, column_name):
        if value is None:
            continue
        if isinstance(value, float) and isnan(value):
            continue
        text = str(value).strip()
        if text:
            texts.append(text)
    return texts


def _semantic_summary(llm_payload: dict[str, Any] | None) -> dict[str, Any]:
    if not llm_payload:
        return {"themes": [], "severity": "unknown"}

    items = llm_payload.get("items", [])
    themes = sorted(
        {
            str(item.get("subtheme"))
            for item in items
            if isinstance(item, dict) and item.get("subtheme")
        }
    )
    severities = [
        item.get("severity")
        for item in items
        if isinstance(item, dict) and item.get("severity")
    ]
    return {"themes": themes, "severity": "high" if "high" in severities else "medium"}


def _mark_issue_card_unverified(issue_card: dict[str, Any], metrics: dict[str, Any]) -> None:
    if metrics.get("n") != 0:
        return

    uncertainty = "低置信：续航补能评分无有效样本，当前问题判断待验证"
    issue_card["风险/置信度"] = uncertainty
    issue_card["问题定义"] = f"{MODULE}中「续航补能体验短板」暂无有效评分样本，不能判断是否已形成问题。"
    issue_card["影响范围"] = "无有效样本，待补充数据后确认"
    issue_card["影响人群"] = "无有效样本，待验证"
    actionability = issue_card.get("actionability")
    if isinstance(actionability, dict):
        actionability["scenario"] = issue_card["影响范围"]
        actionability["uncertainty"] = uncertainty


def run_endurance_vertical_slice(
    data: Any,
    period_key: str,
    sheet_name: str = "",
) -> dict[str, Any]:
    metrics = score_metrics(_column_values(data, ENDURANCE_SCORE_COL))
    texts = _text_values(data, ENDURANCE_DISSATISFACTION_COL)
    task = build_subjective_question_task(
        period_key=period_key,
        sheet_name=sheet_name,
        question_name="续航补能不满意原因",
        texts=texts,
    )
    llm_output = FakeLlmProvider().run(task)
    llm_payload = llm_output.model_dump()
    semantic_summary = _semantic_summary(llm_payload)

    evidence = synthesize_evidence(SUBJECT, metrics, semantic_summary)
    evidence.append(
        {
            "evidence_type": "driver",
            "support_status": "待验证",
            "summary": "续航补能评分与总体推荐、产品体验评分的相关性用于衡量贡献方向。",
            "payload": {
                "overall": simple_correlation(data, ENDURANCE_SCORE_COL, OVERALL_RECOMMEND_COL),
                "product": simple_correlation(data, ENDURANCE_SCORE_COL, PRODUCT_EXPERIENCE_COL),
            },
        }
    )
    evidence.append(
        {
            "evidence_type": "distribution",
            "support_status": "参考",
            "summary": "产品体验改进方向和车型分段用于定位问题集中范围。",
            "payload": {
                "product_reason_counts": choice_counts(_column_values(data, PRODUCT_REASON_COL)),
                "vehicle_segment_mean": segment_mean(data, "车辆型号", ENDURANCE_SCORE_COL),
            },
        }
    )

    issue_card = build_issue_card("续航补能体验短板", MODULE, evidence)
    _mark_issue_card_unverified(issue_card, metrics)
    issue_card["样例原声"] = [
        item["evidence_span"]
        for item in llm_payload.get("items", [])[:3]
        if isinstance(item, dict) and item.get("evidence_span")
    ]

    return {
        "period_key": period_key,
        "source_scope": {
            "period_key": period_key,
            "sheet_name": sheet_name,
        },
        "subject": SUBJECT,
        "metrics": metrics,
        "llm": llm_payload,
        "evidence_matrix": evidence,
        "issue_card": issue_card,
    }
