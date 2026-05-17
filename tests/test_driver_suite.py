import numpy as np

from nps_platform.analysis.driver_suite import run_driver_suite


def test_driver_suite_outputs_correlation_and_stability_records():
    target = np.array([10, 9, 8, 6, 5, 9], dtype=float)
    features = {
        "产品体验": np.array([10, 9, 8, 5, 6, 9], dtype=float),
        "售后服务": np.array([8, 8, 7, 6, 5, 8], dtype=float),
    }

    result = run_driver_suite(target=target, features=features, bootstrap_rounds=20, random_seed=7)

    assert result["n"] == 6
    assert {item["feature"] for item in result["correlations"]} == {"产品体验", "售后服务"}
    assert all("pearson" in item for item in result["correlations"])
    assert all("spearman" in item for item in result["correlations"])
    assert result["model"]["r2"] is not None
    assert result["stability"]


def test_driver_suite_does_not_promote_constant_features_as_stable_drivers():
    target = np.array([10, 9, 8, 6, 5, 9], dtype=float)
    features = {
        "常量特征": np.array([1, 1, 1, 1, 1, 1], dtype=float),
    }

    result = run_driver_suite(target=target, features=features, bootstrap_rounds=20, random_seed=7)

    assert result["correlations"][0]["pearson"] is None
    assert result["correlations"][0]["spearman"] is None
    assert result["model"]["r2"] is None
    assert result["stability"] == []


def test_driver_suite_does_not_report_model_fit_for_constant_target():
    target = np.array([5, 5, 5, 5], dtype=float)
    features = {
        "波动特征": np.array([1, 2, 3, 4], dtype=float),
    }

    result = run_driver_suite(target=target, features=features, bootstrap_rounds=20, random_seed=7)

    assert result["correlations"][0]["pearson"] is None
    assert result["correlations"][0]["spearman"] is None
    assert result["model"]["r2"] is None
    assert result["model"]["coefficients"] == []
    assert result["stability"] == []


def test_driver_suite_excludes_constant_features_from_stability_candidates():
    target = np.array([10, 9, 8, 6, 5, 9], dtype=float)
    features = {
        "有效特征": np.array([10, 9, 8, 5, 6, 9], dtype=float),
        "常量特征": np.array([1, 1, 1, 1, 1, 1], dtype=float),
    }

    result = run_driver_suite(target=target, features=features, bootstrap_rounds=20, random_seed=7)

    assert {item["feature"] for item in result["correlations"]} == {"有效特征", "常量特征"}
    assert {item["feature"] for item in result["stability"]} == {"有效特征"}
