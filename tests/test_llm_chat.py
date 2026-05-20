from nps_platform.llm.chat import ChatCallParams, JsonChatClient, build_openai_chat_payload


def test_chat_payload_exposes_editable_call_params():
    payload = build_openai_chat_payload(
        messages=[
            {"role": "system", "content": "system prompt"},
            {"role": "user", "content": "{\"x\":1}"},
        ],
        params=ChatCallParams(
            provider="deepseek",
            model_name="deepseek-v4",
            temperature=0.2,
            max_tokens=1500,
            timeout_seconds=9,
            response_format="json_object",
        ),
    )

    assert payload["model"] == "deepseek-v4"
    assert payload["temperature"] == 0.2
    assert payload["max_tokens"] == 1500
    assert payload["response_format"] == {"type": "json_object"}
    assert payload["messages"][0]["role"] == "system"
    assert payload["messages"][1]["role"] == "user"


def test_fake_chat_client_returns_nps_insight_shape(settings):
    client = JsonChatClient(settings)
    result = client.complete_json(
        system_prompt="prompt",
        payload={
            "analysis_scope": {
                "selected_month": "2026-05",
                "group": {"name": "销售服务"},
            },
            "current_metric": {"nps": 65, "sample_count": 43},
            "trend": [
                {"month": "2026-04", "nps": 54, "sample_count": 324},
                {"month": "2026-05", "nps": 65, "sample_count": 43},
            ],
            "child_groups": [],
        },
        params=ChatCallParams(
            provider="fake",
            model_name="fake-nps-insight-v1",
            temperature=0,
            max_tokens=1200,
            timeout_seconds=1,
            response_format="json_object",
        ),
    )

    assert result.provider == "fake"
    assert result.parsed_json["summary"]
    assert set(result.parsed_json) >= {
        "summary",
        "trend_signals",
        "distribution_signals",
        "child_group_changes",
        "data_warnings",
        "limitations",
    }
