from nps_platform.llm.subjective_pipeline import build_subjective_unit, parse_subjective_output


def test_subjective_unit_uses_one_month_one_question_context():
    unit = build_subjective_unit(
        period_key="2026-04",
        question_id="q-endurance-text",
        question_name="续航补能不满意原因",
        upstream_context={"score_question": "续航补能评分", "score_filter": "0-8"},
        texts=["高速能耗偏高", "充电速度慢"],
        max_samples=10,
    )

    assert unit["unit_key"] == "2026-04:q-endurance-text"
    assert unit["period_key"] == "2026-04"
    assert unit["question_id"] == "q-endurance-text"
    assert unit["upstream_context"]["score_filter"] == "0-8"
    assert unit["texts"] == ["高速能耗偏高", "充电速度慢"]


def test_subjective_unit_filters_missing_texts_without_serializing_nulls():
    unit = build_subjective_unit(
        period_key="2026-04",
        question_id="q-endurance-text",
        question_name="续航补能不满意原因",
        upstream_context={},
        texts=[None, "", "  ", "真实反馈"],
        max_samples=10,
    )

    assert unit["texts"] == ["真实反馈"]


def test_parse_subjective_output_normalizes_required_fields():
    parsed = parse_subjective_output(
        {
            "items": [
                {
                    "theme": "能耗偏高",
                    "subtheme": "高速能耗",
                    "sentiment": "negative",
                    "severity": "high",
                    "evidence_text": "高速能耗偏高",
                    "confidence": 0.82,
                }
            ]
        }
    )

    assert parsed["items"][0]["theme"] == "能耗偏高"
    assert parsed["items"][0]["severity"] == "high"
    assert parsed["items"][0]["needs_review"] is False
    assert parsed["item_count"] == 1


def test_parse_subjective_output_strips_text_fields_and_flags_missing_values():
    parsed = parse_subjective_output(
        {
            "items": [
                {
                    "theme": "  能耗偏高  ",
                    "subtheme": None,
                    "sentiment": " negative ",
                    "severity": " high ",
                    "evidence_text": "  高速能耗偏高  ",
                    "confidence": "0.55",
                }
            ]
        }
    )
    item = parsed["items"][0]

    assert item["theme"] == "能耗偏高"
    assert item["subtheme"] == ""
    assert item["sentiment"] == "negative"
    assert item["severity"] == "high"
    assert item["evidence_text"] == "高速能耗偏高"
    assert item["confidence"] == 0.55
    assert item["missing_fields"] == ["subtheme"]
    assert item["needs_review"] is True


def test_parse_subjective_output_sanitizes_non_finite_and_out_of_range_confidence():
    parsed = parse_subjective_output(
        {
            "items": [
                {
                    "theme": "能耗",
                    "subtheme": "高速",
                    "sentiment": "negative",
                    "severity": "high",
                    "evidence_text": "高速能耗偏高",
                    "confidence": "nan",
                },
                {
                    "theme": "补能",
                    "subtheme": "速度",
                    "sentiment": "negative",
                    "severity": "medium",
                    "evidence_text": "充电慢",
                    "confidence": 2,
                },
                {
                    "theme": "座舱",
                    "subtheme": "语音",
                    "sentiment": "negative",
                    "severity": "low",
                    "evidence_text": "误唤醒",
                    "confidence": -1,
                },
            ]
        }
    )

    assert parsed["items"][0]["confidence"] == 0.0
    assert parsed["items"][0]["needs_review"] is True
    assert parsed["items"][0]["confidence_was_invalid"] is True
    assert parsed["items"][1]["confidence"] == 1.0
    assert parsed["items"][1]["needs_review"] is True
    assert parsed["items"][1]["confidence_was_invalid"] is True
    assert parsed["items"][2]["confidence"] == 0.0
    assert parsed["items"][2]["needs_review"] is True
    assert parsed["items"][2]["confidence_was_invalid"] is True
