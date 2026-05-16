from __future__ import annotations

from collections import Counter
from math import isnan
from typing import Any, Iterable


def _iter_values(series: Any) -> Iterable[Any]:
    if series is None:
        return []
    if isinstance(series, dict):
        return series.values()
    if isinstance(series, str):
        return [series]
    if hasattr(series, "dropna"):
        return series.dropna()
    try:
        return iter(series)
    except TypeError:
        return [series]


def choice_counts(series: Any, separator: str = ",") -> dict[str, int]:
    counts: Counter[str] = Counter()
    for value in _iter_values(series):
        if value is None:
            continue
        if isinstance(value, float) and isnan(value):
            continue
        text = str(value).strip()
        if not text:
            continue
        parts = [part.strip() for part in text.split(separator) if part.strip()]
        counts.update(parts or [text])
    return dict(counts)
