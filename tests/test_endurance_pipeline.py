from pathlib import Path

from nps_platform.analysis.cooccurrence import choice_counts
from nps_platform.analysis.drivers import simple_correlation
from nps_platform.analysis.pipeline import run_endurance_vertical_slice
from nps_platform.analysis.segments import segment_mean
from nps_platform.importers.excel_importer import inspect_workbook


def _metric_evidence(result):
    return next(
        item
        for item in result["evidence_matrix"]
        if item["evidence_type"] == "metric"
    )


def test_endurance_pipeline_returns_evidence_and_issue_card_for_records():
    records = [
        {
            "车辆型号": "阿维塔12",
            "综合您的整体体验，您有多大可能推荐阿维塔？": 7,
            "产品体验": 6,
            "您选择【产品体验】的原因": "续航补能",
            "您对“续航补能”是否满意？": 5,
            "您认为“续航补能”哪些方面让您不满意？": "高速续航打折，充电速度不稳定",
        },
        {
            "车辆型号": "阿维塔12",
            "综合您的整体体验，您有多大可能推荐阿维塔？": 10,
            "产品体验": 9,
            "您选择【产品体验】的原因": "",
            "您对“续航补能”是否满意？": 9,
            "您认为“续航补能”哪些方面让您不满意？": "",
        },
    ]

    result = run_endurance_vertical_slice(records, period_key="2026-04")

    assert result["period_key"] == "2026-04"
    assert result["subject"] == "续航补能"
    assert result["metrics"]["n"] == 2
    assert result["issue_card"]["title"] == "续航补能体验短板"
    assert result["evidence_matrix"][0]["evidence_type"] == "metric"


def test_endurance_pipeline_preserves_source_sheet_as_metadata_only():
    result = run_endurance_vertical_slice(
        [
            {
                "车辆型号": "阿维塔12",
                "综合您的整体体验，您有多大可能推荐阿维塔？": 8,
                "产品体验": 7,
                "您对“续航补能”是否满意？": 6,
                "您认为“续航补能”哪些方面让您不满意？": "高速续航打折",
            }
        ],
        period_key="90d",
        sheet_name="90天NPS源数据",
    )

    assert result["source_scope"] == {
        "period_key": "90d",
        "sheet_name": "90天NPS源数据",
    }
    assert result["period_key"] == "90d"


def test_endurance_helpers_accept_lightweight_dataframe_like_inputs():
    class LightweightFrame:
        def __init__(self, records):
            self._records = records

        def to_dict(self, orient="records"):
            assert orient == "records"
            return self._records

    frame = LightweightFrame(
        [
            {"车型": "A", "总体": "10", "续航": "9", "原因": "续航补能,充电速度"},
            {"车型": "A", "总体": 8, "续航": 6, "原因": "续航补能"},
            {"车型": "B", "总体": None, "续航": "", "原因": None},
        ]
    )

    assert segment_mean(frame, "车型", "续航") == {"A": 7.5}
    assert choice_counts(["续航补能,充电速度", "续航补能", None, ""]) == {
        "续航补能": 2,
        "充电速度": 1,
    }
    assert simple_correlation(frame, "续航", "总体") == {
        "method": "pearson",
        "correlation": 1.0,
        "n": 2,
    }
    assert simple_correlation([{"x": "1", "y": None}], "x", "y") == {
        "method": "pearson",
        "correlation": None,
        "n": 0,
    }


def test_endurance_pipeline_marks_empty_data_as_unverified():
    result = run_endurance_vertical_slice([], period_key="2026-04")

    assert result["metrics"]["n"] == 0
    metric_evidence = _metric_evidence(result)
    assert metric_evidence["support_status"] in {"待验证", "无数据"}
    assert "无有效样本" in metric_evidence["summary"]
    assert "支持" not in metric_evidence["support_status"]
    uncertainty = result["issue_card"]["actionability"]["uncertainty"]
    assert "无有效样本" in uncertainty or "待验证" in uncertainty


def test_endurance_pipeline_marks_missing_or_non_numeric_scores_as_unverified():
    missing_score_result = run_endurance_vertical_slice(
        [{"车辆型号": "阿维塔12", "产品体验": 8}],
        period_key="2026-04",
    )
    non_numeric_result = run_endurance_vertical_slice(
        [
            {
                "车辆型号": "阿维塔12",
                "您对“续航补能”是否满意？": "bad",
                "您认为“续航补能”哪些方面让您不满意？": "高速续航打折",
            }
        ],
        period_key="2026-04",
    )

    for result in [missing_score_result, non_numeric_result]:
        assert result["metrics"]["n"] == 0
        metric_evidence = _metric_evidence(result)
        assert metric_evidence["support_status"] in {"待验证", "无数据"}
        assert "支持" not in metric_evidence["support_status"]
        uncertainty = result["issue_card"]["风险/置信度"]
        assert "无有效样本" in uncertainty or "待验证" in uncertainty


def test_simple_correlation_returns_none_for_insufficient_constant_or_non_numeric_values():
    assert simple_correlation([{"x": 1, "y": 2}], "x", "y") == {
        "method": "pearson",
        "correlation": None,
        "n": 1,
    }
    assert simple_correlation(
        [{"x": 1, "y": 2}, {"x": 1, "y": 4}],
        "x",
        "y",
    ) == {"method": "pearson", "correlation": None, "n": 2}
    assert simple_correlation(
        [{"x": "bad", "y": 2}, {"x": "", "y": 4}],
        "x",
        "y",
    ) == {"method": "pearson", "correlation": None, "n": 0}


def test_endurance_pipeline_regression_on_real_april_overall_sheet():
    project_root = Path(__file__).resolve().parents[1]
    workbook = inspect_workbook(project_root / "NPS—VOC -4月 - PNPS.xlsx")
    april_overall = next(
        sheet for sheet in workbook.sheets if sheet.sheet_name == "4月总体"
    )

    result = run_endurance_vertical_slice(april_overall.rows, period_key="2026-04")

    assert result["metrics"]["n"] == 324
    assert result["issue_card"]["title"] == "续航补能体验短板"
    assert {"metric", "llm_semantic", "driver"}.issubset(
        {item["evidence_type"] for item in result["evidence_matrix"]}
    )
    assert len(result["llm"]["items"]) > 0
