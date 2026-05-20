from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Literal

import httpx

from nps_platform.config import Settings
from nps_platform.llm.providers import (
    LlmProviderConfigurationError,
    LlmProviderResponseParseError,
    LlmProviderTransportError,
)


ResponseFormat = Literal["json_object"]


@dataclass(frozen=True)
class ChatCallParams:
    provider: str
    model_name: str
    temperature: float = 0
    max_tokens: int | None = None
    timeout_seconds: float = 45
    response_format: ResponseFormat | None = None


@dataclass(frozen=True)
class JsonChatResult:
    provider: str
    model_name: str
    raw_response_json: dict[str, Any]
    parsed_json: dict[str, Any]


def build_openai_chat_payload(
    *,
    messages: list[dict[str, str]],
    params: ChatCallParams,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "model": params.model_name,
        "messages": messages,
        "temperature": params.temperature,
    }
    if params.max_tokens is not None:
        payload["max_tokens"] = params.max_tokens
    if params.response_format == "json_object":
        payload["response_format"] = {"type": "json_object"}
    return payload


class JsonChatClient:
    def __init__(self, settings: Settings):
        self.settings = settings

    def complete_json(
        self,
        *,
        system_prompt: str,
        payload: dict[str, Any],
        params: ChatCallParams,
    ) -> JsonChatResult:
        provider = params.provider.lower()
        if provider == "fake":
            parsed = _fake_json_result(payload)
            return JsonChatResult(
                provider="fake",
                model_name=params.model_name,
                raw_response_json={"choices": [{"message": {"content": json.dumps(parsed)}}]},
                parsed_json=parsed,
            )
        if provider == "deepseek":
            return self._complete_openai_compatible(
                base_url=self.settings.deepseek_base_url,
                api_key=self.settings.deepseek_api_key,
                system_prompt=system_prompt,
                payload=payload,
                params=params,
            )
        raise LlmProviderConfigurationError(f"Unsupported chat provider: {params.provider}")

    @staticmethod
    def _parse_chat_response(raw_response_json: dict[str, Any]) -> dict[str, Any]:
        try:
            content = raw_response_json["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise LlmProviderResponseParseError(
                "Chat response missing choices[0].message.content"
            ) from exc
        try:
            parsed = json.loads(content)
        except json.JSONDecodeError as exc:
            raise LlmProviderResponseParseError("Chat response content is not valid JSON") from exc
        if not isinstance(parsed, dict):
            raise LlmProviderResponseParseError("Chat JSON response must be an object")
        return parsed

    def _complete_openai_compatible(
        self,
        *,
        base_url: str,
        api_key: str,
        system_prompt: str,
        payload: dict[str, Any],
        params: ChatCallParams,
    ) -> JsonChatResult:
        if not api_key:
            raise LlmProviderConfigurationError("API key is required for chat provider")
        if not base_url:
            raise LlmProviderConfigurationError("Base URL is required for chat provider")

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
        ]
        try:
            response = httpx.post(
                f"{base_url.rstrip('/')}/chat/completions",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json=build_openai_chat_payload(messages=messages, params=params),
                timeout=params.timeout_seconds,
            )
            response.raise_for_status()
            raw_response_json = response.json()
        except httpx.HTTPError as exc:
            raise LlmProviderTransportError(str(exc)) from exc
        except json.JSONDecodeError as exc:
            raise LlmProviderTransportError("Chat provider response is not valid JSON") from exc

        return JsonChatResult(
            provider=params.provider,
            model_name=params.model_name,
            raw_response_json=raw_response_json,
            parsed_json=self._parse_chat_response(raw_response_json),
        )


def _fake_json_result(payload: dict[str, Any]) -> dict[str, Any]:
    scope = payload.get("analysis_scope") or {}
    group = scope.get("group") or {}
    selected_month = scope.get("selected_month") or "当前月份"
    group_name = group.get("name") or "当前 Group"
    current_metric = payload.get("current_metric") or {}
    nps = current_metric.get("nps")
    sample_count = current_metric.get("sample_count")

    evidence = f"{selected_month} {group_name} NPS={nps}, 样本量={sample_count}"
    return {
        "summary": f"{group_name} 在 {selected_month} 的 NPS 为 {nps}，当前样本量为 {sample_count}。",
        "trend_signals": [
            {
                "title": "当前月份读数",
                "detail": "fake provider 仅用于链路测试，按输入指标生成可审计摘要。",
                "evidence": [evidence],
            }
        ],
        "distribution_signals": [],
        "child_group_changes": [],
        "data_warnings": [] if sample_count else ["当前输入缺少有效样本量。"],
        "limitations": ["本洞察不包含因果归因、主观语义和行动建议。"],
    }
