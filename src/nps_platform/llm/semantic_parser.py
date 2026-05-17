from __future__ import annotations

from typing import Any

REQUIRED_SEMANTIC_FIELDS = {
    "text",
    "theme",
    "subtheme",
    "affected_object",
    "journey_stage",
    "sentiment",
    "severity",
    "user_need",
    "evidence_span",
    "suggested_action_seed",
    "confidence",
    "taxonomy_status",
}


class SemanticParseError(ValueError):
    pass


def parse_automotive_semantic_output(raw_output: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(raw_output, dict):
        raise SemanticParseError("LLM raw output must be a JSON object")
    raw_items = raw_output.get("items")
    if not isinstance(raw_items, list):
        raise SemanticParseError("LLM raw output must contain list field: items")

    items = [_normalize_item(item) for item in raw_items if isinstance(item, dict)]
    return {"items": items, "item_count": len(items)}


def _normalize_item(item: dict[str, Any]) -> dict[str, Any]:
    missing_fields = sorted(
        field for field in REQUIRED_SEMANTIC_FIELDS if _is_missing(item.get(field))
    )
    confidence, confidence_invalid = _confidence(item.get("confidence"))
    return {
        "text": _string(item.get("text")),
        "theme": _string(item.get("theme")),
        "subtheme": _string(item.get("subtheme")),
        "affected_object": _string(item.get("affected_object")),
        "journey_stage": _string(item.get("journey_stage")),
        "sentiment": _string(item.get("sentiment") or "neutral"),
        "severity": _string(item.get("severity") or "medium"),
        "user_need": _string(item.get("user_need")),
        "evidence_span": _string(item.get("evidence_span") or item.get("evidence_text")),
        "suggested_action_seed": _string(item.get("suggested_action_seed")),
        "confidence": confidence,
        "taxonomy_status": _string(item.get("taxonomy_status") or "review_required"),
        "missing_fields": missing_fields,
        "needs_review": bool(missing_fields) or confidence_invalid or confidence < 0.6,
    }


def _is_missing(value: Any) -> bool:
    return value is None or (isinstance(value, str) and not value.strip())


def _string(value: Any) -> str:
    return "" if value is None else str(value).strip()


def _confidence(value: Any) -> tuple[float, bool]:
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return 0.0, True
    if parsed < 0:
        return 0.0, True
    if parsed > 1:
        return 1.0, True
    return parsed, False
