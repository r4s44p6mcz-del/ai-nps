from __future__ import annotations

import json
from typing import Any, Protocol
from uuid import uuid4

import httpx

from nps_platform.config import Settings
from nps_platform.schemas.llm import LlmSemanticOutput, LlmTaskInput, SemanticItem


class LlmProviderConfigurationError(ValueError):
    pass


class LlmProviderCallError(RuntimeError):
    pass


class LlmProviderTransportError(LlmProviderCallError):
    pass


class LlmProviderResponseParseError(LlmProviderCallError):
    pass


class JsonLlmProvider(Protocol):
    provider: str
    model_name: str

    def run_json(self, *, prompt: str, payload: dict[str, Any]) -> dict[str, Any]:
        ...


class FakeLlmProvider:
    model_id = "fake-rule-provider"

    def run(self, task: LlmTaskInput) -> LlmSemanticOutput:
        items = []
        for text in task.texts:
            if "高速" in text or "续航" in text:
                subtheme = "高速续航衰减"
                affected_object = "电池续航"
            elif "充电" in text:
                subtheme = "补能效率"
                affected_object = "充电体验"
            else:
                subtheme = "其他续航补能问题"
                affected_object = "续航补能"

            items.append(
                SemanticItem(
                    text=text,
                    theme="续航补能",
                    subtheme=subtheme,
                    affected_object=affected_object,
                    journey_stage="日常用车/长途补能",
                    sentiment="negative",
                    severity="high" if "不稳定" in text or "打折" in text else "medium",
                    user_need="获得稳定、可信、可预期的续航与补能体验",
                    evidence_span=text[:80],
                    suggested_action_seed="按车型、场景和温度复核续航表现，并核查充电速度波动原因",
                    confidence=0.8,
                    taxonomy_status="existing",
                )
            )

        return LlmSemanticOutput(
            model_id=self.model_id,
            prompt_version="subjective_semantic_v1",
            run_id=str(uuid4()),
            items=items,
        )


class FakeJsonLlmProvider:
    provider = "fake"

    def __init__(self, model_name: str = "fake-rule-provider"):
        self.model_name = model_name

    def run_json(self, *, prompt: str, payload: dict[str, Any]) -> dict[str, Any]:
        task = LlmTaskInput(
            task_key=str(payload.get("unit_key") or "fake"),
            period_key=str(payload.get("period_key") or ""),
            sheet_name=str(payload.get("sheet_name") or ""),
            question_name=str(payload.get("question_name") or ""),
            texts=[str(text) for text in payload.get("texts", [])],
            prompt_template=prompt,
            model_params={},
        )
        output = FakeLlmProvider().run(task).model_dump()
        output["model_id"] = self.model_name
        return output


class DeepSeekJsonLlmProvider:
    provider = "deepseek"

    def __init__(
        self,
        *,
        api_key: str,
        base_url: str,
        model_name: str,
        timeout_seconds: float = 45,
    ):
        if not api_key:
            raise LlmProviderConfigurationError("DEEPSEEK_API_KEY is required for deepseek provider")
        if not base_url:
            raise LlmProviderConfigurationError("DEEPSEEK_BASE_URL is required for deepseek provider")
        if not model_name:
            raise LlmProviderConfigurationError("DEEPSEEK_MODEL is required for deepseek provider")
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.model_name = model_name
        self.timeout_seconds = timeout_seconds

    def build_request_payload(
        self,
        *,
        prompt: str,
        payload: dict[str, Any],
        response_format: bool,
    ) -> dict[str, Any]:
        request_payload = {
            "model": self.model_name,
            "messages": [
                {"role": "system", "content": prompt},
                {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
            ],
            "temperature": 0,
        }
        if response_format:
            request_payload["response_format"] = {"type": "json_object"}
        return request_payload

    def run_json(self, *, prompt: str, payload: dict[str, Any]) -> dict[str, Any]:
        try:
            raw = self._post(prompt=prompt, payload=payload, response_format=True)
            return self._parse_response(raw)
        except LlmProviderResponseParseError:
            raw = self._post(prompt=prompt, payload=payload, response_format=False)
            return self._parse_response(raw)

    def _post(
        self,
        *,
        prompt: str,
        payload: dict[str, Any],
        response_format: bool,
    ) -> dict[str, Any]:
        try:
            response = httpx.post(
                f"{self.base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                json=self.build_request_payload(
                    prompt=prompt,
                    payload=payload,
                    response_format=response_format,
                ),
                timeout=self.timeout_seconds,
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPError as exc:
            raise LlmProviderTransportError(str(exc)) from exc
        except json.JSONDecodeError as exc:
            raise LlmProviderTransportError("LLM provider response is not valid JSON") from exc

    @staticmethod
    def _parse_response(raw: dict[str, Any]) -> dict[str, Any]:
        try:
            content = raw["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise LlmProviderResponseParseError(
                "DeepSeek response missing choices[0].message.content"
            ) from exc
        try:
            parsed = json.loads(content)
        except json.JSONDecodeError as exc:
            raise LlmProviderResponseParseError(
                "DeepSeek response content is not valid JSON"
            ) from exc
        if not isinstance(parsed, dict):
            raise LlmProviderResponseParseError("DeepSeek JSON response must be an object")
        return parsed


def resolve_json_provider(
    settings: Settings,
    *,
    provider_name: str | None = None,
    model_name: str | None = None,
) -> JsonLlmProvider:
    provider = (provider_name or settings.default_llm_provider or "fake").lower()
    if provider == "fake":
        return FakeJsonLlmProvider(model_name=model_name or "fake-rule-provider")
    if provider == "deepseek":
        return DeepSeekJsonLlmProvider(
            api_key=settings.deepseek_api_key,
            base_url=settings.deepseek_base_url,
            model_name=model_name or settings.deepseek_model,
            timeout_seconds=settings.llm_request_timeout_seconds,
        )
    raise LlmProviderConfigurationError(f"Unsupported LLM provider: {provider}")
