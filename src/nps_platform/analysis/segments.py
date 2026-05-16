from __future__ import annotations

from collections import defaultdict
from math import isnan
from typing import Any, Iterable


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


def _to_float(value: Any) -> float | None:
    if value is None or value == "":
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if isnan(number):
        return None
    return number


def segment_mean(data: Any, segment_col: str, score_col: str) -> dict[str, float]:
    grouped: dict[str, list[float]] = defaultdict(list)
    for row in _iter_records(data):
        segment = row.get(segment_col)
        score = _to_float(row.get(score_col))
        if segment is None or str(segment).strip() == "" or score is None:
            continue
        grouped[str(segment)].append(score)

    return {
        segment: sum(values) / len(values)
        for segment, values in grouped.items()
        if values
    }
