from __future__ import annotations

from typing import Any


def synthesize_evidence(
    subject: str,
    metric_summary: dict[str, Any],
    semantic_summary: dict[str, Any],
) -> list[dict[str, Any]]:
    n = metric_summary.get("n")
    low_rate = metric_summary.get("low_rate_0_8")
    has_no_metric_sample = n == 0 or low_rate is None
    if not has_no_metric_sample:
        metric_support = "支持" if isinstance(low_rate, int | float) and low_rate >= 0.5 else "部分支持"
        metric_summary_text = f"{subject}低分率为{low_rate}, 均值为{metric_summary.get('mean')}"
    else:
        metric_support = "无数据"
        metric_summary_text = f"{subject}无有效样本，低分率和均值不可判断"

    themes = semantic_summary.get("themes") or []
    semantic_support = "支持" if themes else "待验证"
    theme_text = "、".join(str(theme) for theme in themes) if themes else "暂无稳定主题"

    return [
        {
            "evidence_type": "metric",
            "support_status": metric_support,
            "summary": metric_summary_text,
            "payload": metric_summary,
        },
        {
            "evidence_type": "llm_semantic",
            "support_status": semantic_support,
            "summary": f"{subject}主观反馈主题包括：{theme_text}",
            "payload": semantic_summary,
        },
    ]
