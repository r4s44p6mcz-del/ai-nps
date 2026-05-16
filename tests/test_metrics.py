from nps_platform.analysis.metrics import score_metrics


EMPTY_SUMMARY = {
    "n": 0,
    "mean": None,
    "promoter_count": 0,
    "passive_count": 0,
    "detractor_count": 0,
    "nps_like": None,
    "low_rate_0_8": None,
}


def test_score_metrics_calculates_nps_like_and_low_rate():
    result = score_metrics([10, 9, 8, 6, 5])

    assert result["n"] == 5
    assert result["mean"] == 7.6
    assert result["promoter_count"] == 2
    assert result["passive_count"] == 1
    assert result["detractor_count"] == 2
    assert result["nps_like"] == 0.0
    assert result["low_rate_0_8"] == 0.6


def test_score_metrics_ignores_blank_and_non_numeric_values():
    result = score_metrics([10, "9", None, "", "bad"])

    assert result["n"] == 2
    assert result["mean"] == 9.5
    assert result["promoter_count"] == 2
    assert result["passive_count"] == 0
    assert result["detractor_count"] == 0
    assert result["nps_like"] == 1.0
    assert result["low_rate_0_8"] == 0.0


def test_score_metrics_classifies_standard_boundaries():
    result = score_metrics([6, 7, 8, 9, 10])

    assert result["n"] == 5
    assert result["promoter_count"] == 2
    assert result["passive_count"] == 2
    assert result["detractor_count"] == 1
    assert result["nps_like"] == 0.2
    assert result["low_rate_0_8"] == 0.6


def test_score_metrics_returns_empty_summary_for_empty_iterable():
    assert score_metrics([]) == EMPTY_SUMMARY


def test_score_metrics_returns_empty_summary_for_none_input():
    assert score_metrics(None) == EMPTY_SUMMARY


def test_score_metrics_returns_empty_summary_for_no_valid_scores():
    result = score_metrics([None, "", "bad"])

    assert result == EMPTY_SUMMARY
