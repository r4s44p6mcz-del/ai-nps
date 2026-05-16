from __future__ import annotations

from math import isnan, sqrt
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


def simple_correlation(data: Any, x_col: str, y_col: str) -> dict[str, float | int | str | None]:
    pairs: list[tuple[float, float]] = []
    for row in _iter_records(data):
        x_value = _to_float(row.get(x_col))
        y_value = _to_float(row.get(y_col))
        if x_value is not None and y_value is not None:
            pairs.append((x_value, y_value))

    n = len(pairs)
    if n < 2:
        return {"method": "pearson", "correlation": None, "n": n}

    xs = [pair[0] for pair in pairs]
    ys = [pair[1] for pair in pairs]
    mean_x = sum(xs) / n
    mean_y = sum(ys) / n
    numerator = sum((x - mean_x) * (y - mean_y) for x, y in pairs)
    sum_sq_x = sum((x - mean_x) ** 2 for x in xs)
    sum_sq_y = sum((y - mean_y) ** 2 for y in ys)
    denominator = sqrt(sum_sq_x * sum_sq_y)
    correlation = None if denominator == 0 else numerator / denominator

    return {"method": "pearson", "correlation": correlation, "n": n}
