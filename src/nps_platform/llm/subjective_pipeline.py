from __future__ import annotations

import math
from typing import Any

REQUIRED_FIELDS = {
    "theme",
    "subtheme",
    "sentiment",
    "severity",
    "evidence_text",
    "confidence",
}


def build_subjective_unit(
    *,
    period_key: str,
    question_id: str,
    question_name: str,
    upstream_context: dict[str, Any] | None,
    texts: list[Any],
    max_samples: int = 80,
) -> dict[str, Any]:
    capped_max_samples = max(0, max_samples)
    clean_texts = [
        text.strip()
        for text in texts
        if isinstance(text, str) and text.strip()
    ]

    return {
        "unit_key": f"{period_key}:{question_id}",
        "period_key": period_key,
        "question_id": question_id,
        "question_name": question_name,
        "upstream_context": upstream_context or {},
        "texts": clean_texts[:capped_max_samples],
        "input_policy": {
            "principle": "one_month_one_open_question",
            "max_samples": capped_max_samples,
        },
    }


def parse_subjective_output(raw_output: dict[str, Any]) -> dict[str, Any]:
    raw_items = raw_output.get("items", []) if isinstance(raw_output, dict) else []
    if not isinstance(raw_items, list):
        raw_items = []
    normalized_items = [_normalize_item(item) for item in raw_items if isinstance(item, dict)]

    return {
        "items": normalized_items,
        "item_count": len(normalized_items),
    }


def _normalize_item(item: dict[str, Any]) -> dict[str, Any]:
    missing_fields = sorted(field for field in REQUIRED_FIELDS if _is_missing(item.get(field)))
    confidence = _to_float(item.get("confidence"))

    normalized = {
        "theme": _to_clean_string(item.get("theme")),
        "subtheme": _to_clean_string(item.get("subtheme")),
        "sentiment": _to_clean_string(item.get("sentiment") or "neutral"),
        "severity": _to_clean_string(item.get("severity") or "medium"),
        "evidence_text": _to_clean_string(item.get("evidence_text")),
    }
    normalized["confidence"] = confidence
    normalized["missing_fields"] = missing_fields
    normalized["needs_review"] = bool(missing_fields) or confidence < 0.6
    return normalized


def _is_missing(value: Any) -> bool:
    return value is None or (isinstance(value, str) and not value.strip())


def _to_float(value: Any) -> float:
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return 0.0
    if not math.isfinite(parsed):
        return 0.0
    return min(1.0, max(0.0, parsed))


def _to_clean_string(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()
