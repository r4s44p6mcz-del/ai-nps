from nps_platform.analysis.evidence import synthesize_evidence
from nps_platform.analysis.issue_cards import build_issue_card


def test_synthesize_evidence_returns_metric_and_semantic_items():
    evidence = synthesize_evidence(
        subject="续航补能",
        metric_summary={"low_rate_0_8": 0.62, "mean": 6.1},
        semantic_summary={"themes": ["高速续航衰减", "充电速度不稳定"], "severity": "high"},
    )

    assert [item["evidence_type"] for item in evidence] == ["metric", "llm_semantic"]
    for item in evidence:
        assert set(item) == {"evidence_type", "support_status", "summary", "payload"}
        assert item["support_status"]
        assert item["summary"]
        assert isinstance(item["payload"], dict)


def test_synthesize_evidence_marks_empty_metrics_as_unverified():
    evidence = synthesize_evidence(
        subject="续航补能",
        metric_summary={"n": 0, "low_rate_0_8": None, "mean": None},
        semantic_summary={"themes": [], "severity": "unknown"},
    )

    metric_evidence = evidence[0]
    assert metric_evidence["evidence_type"] == "metric"
    assert metric_evidence["support_status"] in {"待验证", "无数据"}
    assert "支持" not in metric_evidence["support_status"]
    assert "无有效样本" in metric_evidence["summary"]
    assert "不可判断" in metric_evidence["summary"]


def test_issue_card_contains_actionability_fields():
    evidence = synthesize_evidence(
        subject="续航补能",
        metric_summary={"low_rate_0_8": 0.62, "mean": 6.1},
        semantic_summary={"themes": ["高速续航衰减", "充电速度不稳定"], "severity": "high"},
    )
    card = build_issue_card("续航补能体验短板", "产品体验", evidence)

    assert card["title"] == "续航补能体验短板"
    assert card["所属模块"] == "产品体验"
    assert "问题定义" in card
    assert "影响人群" in card
    assert "影响范围" in card
    assert "建议动作" in card
    assert "验证指标" in card
    assert "风险/置信度" in card
    assert "样例原声" in card
    assert "适用专业域" in card
    assert card["证据链"][0]["evidence_type"] == "metric"

    actionability = card["actionability"]
    assert actionability["specific_object"] == card["title"]
    assert actionability["scenario"] == card["影响范围"]
    assert actionability["actions"] == card["建议动作"]
    assert actionability["validation_metrics"] == card["验证指标"]
    assert actionability["uncertainty"] == card["风险/置信度"]
