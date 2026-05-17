import json

import pytest

from nps_platform.config import Settings
from nps_platform.llm.prompts import SUBJECTIVE_SEMANTIC_PROMPT_V1
from nps_platform.llm.providers import (
    DeepSeekJsonLlmProvider,
    FakeJsonLlmProvider,
    FakeLlmProvider,
    LlmProviderConfigurationError,
    LlmProviderResponseParseError,
    LlmProviderTransportError,
    resolve_json_provider,
)
from nps_platform.llm.semantic_tasks import build_subjective_question_task
from nps_platform.schemas import api, llm


def test_subjective_semantic_prompt_defines_strict_json_output_contract():
    prompt = SUBJECTIVE_SEMANTIC_PROMPT_V1

    assert "仅输出 JSON" in prompt
    assert "不要 Markdown" in prompt
    assert "不要解释" in prompt
    assert '{ "items": [...] }' in prompt
    assert "confidence 是 0-1 number" in prompt
    assert "sentiment enum: positive, negative, neutral, mixed" in prompt
    assert "severity enum: low, medium, high, critical" in prompt
    assert (
        "taxonomy_status enum: existing, new, merge_candidate, review_required"
        in prompt
    )
    assert "text/theme/subtheme/affected_object/journey_stage 是 string" in prompt
    assert (
        "user_need/evidence_span/suggested_action_seed 是 string"
        in prompt
    )
    assert "保留证据片段" in prompt
    assert "不要空泛战略建议" in prompt


def test_fake_provider_returns_structured_semantics_for_mixed_endurance_text():
    task = build_subjective_question_task(
        period_key="2026-04",
        sheet_name="4月总体",
        question_name="续航补能不满意原因",
        texts=["高速续航打折，充电速度不稳定"],
    )

    output = FakeLlmProvider().run(task)

    assert output.items[0].theme == "续航补能"
    assert output.items[0].subtheme == "高速续航衰减"
    assert output.model_id == "fake-rule-provider"
    assert json.dumps(output.model_dump(), ensure_ascii=False)


def test_fake_provider_returns_empty_items_for_empty_texts():
    task = build_subjective_question_task(
        period_key="2026-04",
        sheet_name="4月总体",
        question_name="续航补能不满意原因",
        texts=[],
    )

    output = FakeLlmProvider().run(task)

    assert output.items == []


def test_schema_package_exports_api_and_llm_modules():
    assert api.HealthResponse(status="ok").status == "ok"
    assert llm.LlmSemanticOutput


def test_fake_json_provider_returns_items_dict():
    provider = FakeJsonLlmProvider(model_name="fake-semantic-v1")
    output = provider.run_json(
        prompt=SUBJECTIVE_SEMANTIC_PROMPT_V1,
        payload={
            "period_key": "2025-09",
            "question_name": "续航补能不满意原因",
            "texts": ["高速续航打折", "充电速度慢"],
        },
    )

    assert provider.provider == "fake"
    assert provider.model_name == "fake-semantic-v1"
    assert len(output["items"]) == 2
    assert output["items"][0]["theme"] == "续航补能"


def test_resolve_deepseek_provider_requires_api_key(monkeypatch):
    monkeypatch.setenv("DEFAULT_LLM_PROVIDER", "deepseek")
    monkeypatch.setenv("DEEPSEEK_API_KEY", "")
    settings = Settings(_env_file=None)

    with pytest.raises(LlmProviderConfigurationError, match="DEEPSEEK_API_KEY"):
        resolve_json_provider(settings, provider_name="deepseek")


def test_resolve_json_provider_rejects_unknown_provider(monkeypatch):
    settings = Settings(_env_file=None)

    with pytest.raises(LlmProviderConfigurationError, match="Unsupported LLM provider"):
        resolve_json_provider(settings, provider_name="unknown")


def test_deepseek_provider_builds_openai_compatible_payload():
    provider = DeepSeekJsonLlmProvider(
        api_key="key",
        base_url="https://example.test",
        model_name="deepseek-v4",
        timeout_seconds=1,
    )

    payload = provider.build_request_payload(
        prompt="system prompt",
        payload={"texts": ["a"]},
        response_format=True,
    )

    assert payload["model"] == "deepseek-v4"
    assert payload["temperature"] == 0
    assert payload["response_format"] == {"type": "json_object"}
    assert payload["messages"][0]["role"] == "system"
    assert payload["messages"][1]["role"] == "user"


def test_resolve_deepseek_provider_uses_configured_timeout(monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "key")
    monkeypatch.setenv("DEEPSEEK_BASE_URL", "https://example.test")
    monkeypatch.setenv("DEEPSEEK_MODEL", "deepseek-v4")
    monkeypatch.setenv("LLM_REQUEST_TIMEOUT_SECONDS", "9.5")
    settings = Settings(_env_file=None)

    provider = resolve_json_provider(settings, provider_name="deepseek")

    assert isinstance(provider, DeepSeekJsonLlmProvider)
    assert provider.timeout_seconds == 9.5


def test_deepseek_provider_does_not_retry_transport_errors(monkeypatch):
    provider = DeepSeekJsonLlmProvider(
        api_key="key",
        base_url="https://example.test",
        model_name="deepseek-v4",
        timeout_seconds=1,
    )
    calls: list[bool] = []

    def fail_post(*, prompt, payload, response_format):
        calls.append(response_format)
        raise LlmProviderTransportError("timed out")

    monkeypatch.setattr(provider, "_post", fail_post)

    with pytest.raises(LlmProviderTransportError, match="timed out"):
        provider.run_json(prompt="prompt", payload={"texts": ["a"]})

    assert calls == [True]


def test_deepseek_provider_retries_when_content_is_not_json(monkeypatch):
    provider = DeepSeekJsonLlmProvider(
        api_key="key",
        base_url="https://example.test",
        model_name="deepseek-v4",
        timeout_seconds=1,
    )
    calls: list[bool] = []

    def post(*, prompt, payload, response_format):
        calls.append(response_format)
        if response_format:
            return {"choices": [{"message": {"content": "not-json"}}]}
        return {"choices": [{"message": {"content": "{\"items\": []}"}}]}

    monkeypatch.setattr(provider, "_post", post)

    assert provider.run_json(prompt="prompt", payload={"texts": ["a"]}) == {"items": []}
    assert calls == [True, False]


def test_deepseek_provider_parse_error_is_typed():
    provider = DeepSeekJsonLlmProvider(
        api_key="key",
        base_url="https://example.test",
        model_name="deepseek-v4",
        timeout_seconds=1,
    )

    with pytest.raises(LlmProviderResponseParseError, match="message.content"):
        provider._parse_response({"choices": []})
