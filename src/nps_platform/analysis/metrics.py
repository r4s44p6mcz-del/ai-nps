from __future__ import annotations

from collections.abc import Iterable
from math import isnan
from typing import Any


def _valid_scores(values: Iterable[Any] | None) -> list[float]:
    if values is None:
        return []

    scores: list[float] = []
    for value in values:
        if value is None or value == "":
            continue
        try:
            score = float(value)
        except (TypeError, ValueError):
            continue
        if isnan(score):
            continue
        scores.append(score)
    return scores


def score_metrics(series: Iterable[Any] | None) -> dict:
    numeric = _valid_scores(series)
    n = len(numeric)
    if n == 0:
        return {
            "n": 0,
            "mean": None,
            "promoter_count": 0,
            "passive_count": 0,
            "detractor_count": 0,
            "nps_like": None,
            "low_rate_0_8": None,
        }

    promoter = sum(score >= 9 for score in numeric)
    passive = sum(7 <= score <= 8 for score in numeric)
    detractor = sum(score <= 6 for score in numeric)
    low_0_8 = sum(score <= 8 for score in numeric)

    return {
        "n": n,
        "mean": sum(numeric) / n,
        "promoter_count": promoter,
        "passive_count": passive,
        "detractor_count": detractor,
        "nps_like": (promoter - detractor) / n,
        "low_rate_0_8": low_0_8 / n,
    }
