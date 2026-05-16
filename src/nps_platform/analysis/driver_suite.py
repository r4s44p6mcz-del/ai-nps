from __future__ import annotations

from typing import Any

import numpy as np
from scipy import stats
from sklearn.linear_model import Ridge
from sklearn.metrics import r2_score
from sklearn.preprocessing import StandardScaler


def run_driver_suite(
    target: Any,
    features: dict[str, Any],
    bootstrap_rounds: int = 100,
    random_seed: int = 42,
) -> dict[str, Any]:
    y_raw = _as_float_array(target)
    feature_names = list(features)
    x_columns = [_as_float_array(features[name]) for name in feature_names]
    y, x_matrix, usable_feature_names = _clean_rows(y_raw, feature_names, x_columns)

    correlations = [
        {
            "feature": feature_name,
            "pearson": _safe_correlation(y, x_matrix[:, index], method="pearson"),
            "spearman": _safe_correlation(y, x_matrix[:, index], method="spearman"),
            "n": int(len(y)),
        }
        for index, feature_name in enumerate(usable_feature_names)
    ]

    coefficients: list[dict[str, Any]] = []
    r2: float | None = None
    if len(y) >= 3 and np.unique(y).size >= 2 and len(usable_feature_names) > 0:
        model_result = _fit_ridge(y, x_matrix, usable_feature_names)
        coefficients = model_result["coefficients"]
        r2 = model_result["r2"]

    return {
        "n": int(len(y)),
        "correlations": correlations,
        "model": {
            "method": "ridge",
            "r2": r2,
            "coefficients": coefficients,
        },
        "stability": _bootstrap_stability(
            y,
            x_matrix,
            usable_feature_names,
            bootstrap_rounds=bootstrap_rounds,
            random_seed=random_seed,
        ),
    }


def _as_float_array(values: Any) -> np.ndarray:
    try:
        array = np.asarray(values, dtype=float)
    except (TypeError, ValueError):
        array = np.asarray([], dtype=float)
    return np.ravel(array)


def _clean_rows(
    target: np.ndarray,
    feature_names: list[str],
    feature_columns: list[np.ndarray],
) -> tuple[np.ndarray, np.ndarray, list[str]]:
    if target.size == 0 or not feature_columns:
        return np.asarray([], dtype=float), np.empty((0, 0), dtype=float), []

    min_length = min([target.size, *(column.size for column in feature_columns)])
    if min_length == 0:
        return np.asarray([], dtype=float), np.empty((0, 0), dtype=float), []

    y = target[:min_length]
    matrix = np.column_stack([column[:min_length] for column in feature_columns])
    finite_mask = np.isfinite(y) & np.all(np.isfinite(matrix), axis=1)
    y = y[finite_mask]
    matrix = matrix[finite_mask]

    usable_indices = [
        index
        for index in range(matrix.shape[1])
        if (
            matrix.shape[0] > 0
            and np.isfinite(matrix[:, index]).all()
        )
    ]
    if not usable_indices:
        return y, np.empty((len(y), 0), dtype=float), []

    return (
        y,
        matrix[:, usable_indices],
        [feature_names[index] for index in usable_indices],
    )


def _safe_correlation(y: np.ndarray, x: np.ndarray, *, method: str) -> float | None:
    if len(y) < 2 or len(x) < 2:
        return None
    if np.unique(y).size < 2 or np.unique(x).size < 2:
        return None

    if method == "pearson":
        statistic = stats.pearsonr(x, y).statistic
    elif method == "spearman":
        statistic = stats.spearmanr(x, y).statistic
    else:
        raise ValueError(f"Unsupported correlation method: {method}")

    return None if not np.isfinite(statistic) else float(statistic)


def _fit_ridge(
    y: np.ndarray,
    x_matrix: np.ndarray,
    feature_names: list[str],
) -> dict[str, Any]:
    variable_indices = _variable_feature_indices(x_matrix)
    if not variable_indices:
        return {"r2": None, "coefficients": []}

    x_matrix = x_matrix[:, variable_indices]
    feature_names = [feature_names[index] for index in variable_indices]
    x_scaled = StandardScaler().fit_transform(x_matrix)
    model = Ridge(alpha=1.0)
    model.fit(x_scaled, y)
    prediction = model.predict(x_scaled)
    r2 = r2_score(y, prediction)

    coefficients = [
        {
            "feature": feature_name,
            "coefficient": float(coefficient),
            "abs_coefficient": float(abs(coefficient)),
        }
        for feature_name, coefficient in zip(feature_names, model.coef_, strict=True)
    ]
    coefficients.sort(key=lambda item: item["abs_coefficient"], reverse=True)
    return {
        "r2": None if not np.isfinite(r2) else float(r2),
        "coefficients": coefficients,
    }


def _variable_feature_indices(x_matrix: np.ndarray) -> list[int]:
    return [
        index
        for index in range(x_matrix.shape[1])
        if np.unique(x_matrix[:, index]).size >= 2
    ]


def _bootstrap_stability(
    y: np.ndarray,
    x_matrix: np.ndarray,
    feature_names: list[str],
    *,
    bootstrap_rounds: int,
    random_seed: int,
) -> list[dict[str, Any]]:
    if len(y) < 3 or x_matrix.shape[1] == 0 or bootstrap_rounds <= 0:
        return []

    variable_indices = _variable_feature_indices(x_matrix)
    if not variable_indices:
        return []

    x_matrix = x_matrix[:, variable_indices]
    feature_names = [feature_names[index] for index in variable_indices]
    top_counts = dict.fromkeys(feature_names, 0)
    successful_rounds = 0
    rng = np.random.default_rng(random_seed)
    for _ in range(bootstrap_rounds):
        sample_indices = rng.integers(0, len(y), size=len(y))
        y_sample = y[sample_indices]
        x_sample = x_matrix[sample_indices]
        if np.unique(y_sample).size < 2:
            continue
        result = _fit_ridge(y_sample, x_sample, feature_names)
        coefficients = result["coefficients"]
        if not coefficients:
            continue
        top_counts[coefficients[0]["feature"]] += 1
        successful_rounds += 1

    if successful_rounds == 0:
        return []

    stability = [
        {
            "feature": feature_name,
            "top_driver_rate": count / successful_rounds,
            "top_driver_count": count,
            "bootstrap_rounds": successful_rounds,
        }
        for feature_name, count in top_counts.items()
    ]
    stability.sort(key=lambda item: item["top_driver_rate"], reverse=True)
    return stability
