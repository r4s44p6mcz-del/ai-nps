from __future__ import annotations

from datetime import UTC, datetime
from time import perf_counter
from typing import Any

from sqlalchemy import select

from nps_platform.config import Settings
from nps_platform.db import make_session_factory
from nps_platform.llm.prompts import SUBJECTIVE_SEMANTIC_PROMPT_V1
from nps_platform.llm.providers import LlmProviderCallError, resolve_json_provider
from nps_platform.llm.semantic_parser import (
    SemanticParseError,
    parse_automotive_semantic_output,
)
from nps_platform.models.ai import (
    LlmRawOutput,
    LlmTask,
    ModelRegistry,
    PipelineDefinition,
    PipelineNodeDefinition,
    PipelineNodeRun,
    PipelineRun,
    PromptTemplate,
    SemanticExtraction,
)
from nps_platform.models.core import QuestionNode
from nps_platform.schemas.workbench import SemanticRunRequest, SemanticRunResponse
from nps_platform.services.analysis_details import AnalysisDetailService
from nps_platform.services.bundles import text_summary


class SemanticRunValidationError(ValueError):
    pass


class SemanticRunService:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.session_factory = make_session_factory(settings.database_url)
        self.detail_service = AnalysisDetailService(settings.database_url)

    def run(
        self,
        *,
        period_key: str,
        object_id: str,
        request: SemanticRunRequest,
    ) -> SemanticRunResponse:
        max_samples = self._max_samples(request.max_samples)
        with self.session_factory() as session:
            selected_object = self.detail_service._selected_object(period_key, object_id)
            object_node = session.get(QuestionNode, selected_object.question_id)
            if object_node is None:
                raise ValueError(f"Unknown analysis object: {object_id}")

            response_select = self.detail_service._response_id_select(
                object_node.survey_version_id,
                period_key,
            )
            semantic_node = self.detail_service._semantic_node(
                session,
                object_node,
                response_select,
            )
            if semantic_node is None:
                raise SemanticRunValidationError("当前对象无法沿问卷结构找到可分析的主观题。")

            text_result = text_summary(
                session,
                semantic_node.id,
                sample_size=max_samples,
                response_id_select=response_select,
            )
            if text_result.count == 0:
                raise SemanticRunValidationError("当前主观题没有有效文本。")

            provider = resolve_json_provider(
                self.settings,
                provider_name=request.provider,
                model_name=request.model_name,
            )
            model = self._model_registry(session, provider.provider, provider.model_name)
            prompt = self._prompt_template(session)
            pipeline = self._pipeline_definition(session)
            pipeline_run = PipelineRun(pipeline_id=pipeline.id, status="running")
            session.add(pipeline_run)
            session.flush()
            node_run = PipelineNodeRun(
                pipeline_run_id=pipeline_run.id,
                node_key="subjective_llm_semantic",
                status="dry_run" if request.dry_run else "running",
                payload_json={"period_key": period_key, "analysis_object_id": object_id},
            )
            session.add(node_run)
            session.flush()

            payload = self._payload(
                period_key=period_key,
                selected_object=selected_object.model_dump(),
                object_node=object_node,
                semantic_node=semantic_node,
                texts=text_result.samples,
                max_samples=max_samples,
            )
            task = LlmTask(
                pipeline_node_run_id=node_run.id,
                task_key=(
                    f"{period_key}:{object_node.survey_version_id}:{semantic_node.id}:"
                    f"subjective_semantic:v1:{datetime.now(UTC).replace(tzinfo=None).isoformat()}"
                ),
                input_scope_json=payload,
                prompt_template_id=prompt.id,
                model_id=model.id,
                max_concurrency=self.settings.llm_max_concurrency,
                batch_size=self.settings.llm_batch_size,
                status="dry_run" if request.dry_run else "running",
            )
            session.add(task)
            session.flush()

            raw_output_id: str | None = None
            parsed_item_count = 0
            warnings: list[str] = []
            if request.dry_run:
                pipeline_run.status = "dry_run"
                node_run.status = "dry_run"
                task.status = "dry_run"
            else:
                raw_output_id, parsed_item_count, warnings = self._execute_provider(
                    session=session,
                    provider=provider,
                    prompt=prompt,
                    payload=payload,
                    task=task,
                    node_run=node_run,
                    pipeline_run=pipeline_run,
                )

            response = SemanticRunResponse(
                task_id=task.id,
                run_id=pipeline_run.id,
                raw_output_id=raw_output_id,
                period_key=period_key,
                analysis_object_id=object_id,
                semantic_question_id=semantic_node.id,
                semantic_question_name=semantic_node.display_name,
                status=task.status,
                dry_run=request.dry_run,
                text_count=text_result.count,
                input_sample_count=len(text_result.samples),
                parsed_item_count=parsed_item_count,
                provider=provider.provider,
                model_name=provider.model_name,
                harness_trace_url=f"/api/harness/llm-tasks/{task.id}",
                warnings=warnings,
            )
            session.commit()
            return response

    def _execute_provider(
        self,
        *,
        session,
        provider,
        prompt: PromptTemplate,
        payload: dict[str, Any],
        task: LlmTask,
        node_run: PipelineNodeRun,
        pipeline_run: PipelineRun,
    ) -> tuple[str, int, list[str]]:
        started = perf_counter()
        warnings: list[str] = []
        try:
            raw_output = provider.run_json(prompt=prompt.template_text, payload=payload)
            parsed = parse_automotive_semantic_output(raw_output)
            task.status = "completed"
            node_run.status = "completed"
            pipeline_run.status = "completed"
        except SemanticParseError as exc:
            raw_output = self._raw_output_payload(locals().get("raw_output"))
            parsed = {"items": [], "item_count": 0}
            task.status = "failed_parse"
            node_run.status = "failed_parse"
            pipeline_run.status = "failed_parse"
            warnings.append(str(exc))
        except LlmProviderCallError as exc:
            raw_output = {"error": str(exc), "items": []}
            parsed = {"items": [], "item_count": 0}
            task.status = "failed_model_call"
            node_run.status = "failed_model_call"
            pipeline_run.status = "failed_model_call"
            warnings.append(str(exc))

        raw = LlmRawOutput(
            llm_task_id=task.id,
            raw_input_json=payload,
            raw_output_json=self._raw_output_payload(raw_output),
            latency_ms=(perf_counter() - started) * 1000,
        )
        session.add(raw)
        session.flush()
        for item in parsed["items"]:
            session.add(
                SemanticExtraction(
                    llm_raw_output_id=raw.id,
                    answer_text_id=None,
                    extraction_json=item,
                    confidence=float(item.get("confidence") or 0),
                )
            )
        return raw.id, parsed["item_count"], warnings

    @staticmethod
    def _payload(
        *,
        period_key: str,
        selected_object: dict[str, Any],
        object_node: QuestionNode,
        semantic_node: QuestionNode,
        texts: list[str],
        max_samples: int,
    ) -> dict[str, Any]:
        return {
            "unit_key": f"{period_key}:{semantic_node.id}",
            "period_key": period_key,
            "survey_version_id": object_node.survey_version_id,
            "sheet_name": "",
            "analysis_object_id": selected_object["object_id"],
            "analysis_object_name": selected_object["display_name"],
            "analysis_level": selected_object["analysis_level"],
            "business_domain": selected_object["business_domain"],
            "survey_path": selected_object["survey_path"],
            "question_id": semantic_node.id,
            "question_name": semantic_node.display_name,
            "texts": texts,
            "input_policy": {
                "principle": "one_month_one_open_question",
                "max_samples": max_samples,
            },
        }

    @staticmethod
    def _max_samples(value: int) -> int:
        return min(500, max(1, value))

    @staticmethod
    def _raw_output_payload(value: Any) -> dict[str, Any]:
        return value if isinstance(value, dict) else {"raw": value, "items": []}

    def _model_registry(self, session, provider: str, model_name: str) -> ModelRegistry:
        model = session.scalar(
            select(ModelRegistry)
            .where(ModelRegistry.provider == provider)
            .where(ModelRegistry.model_name == model_name)
            .limit(1)
        )
        if model is not None:
            return model
        model = ModelRegistry(
            provider=provider,
            model_name=model_name,
            capability_json={
                "base_url": self.settings.deepseek_base_url if provider == "deepseek" else None,
                "api_key_configured": bool(self.settings.deepseek_api_key)
                if provider == "deepseek"
                else False,
                "max_concurrency": self.settings.llm_max_concurrency,
                "batch_size": self.settings.llm_batch_size,
            },
        )
        session.add(model)
        session.flush()
        return model

    @staticmethod
    def _prompt_template(session) -> PromptTemplate:
        prompt = session.scalar(
            select(PromptTemplate)
            .where(PromptTemplate.prompt_key == "subjective_semantic")
            .where(PromptTemplate.version == "v1")
            .limit(1)
        )
        if prompt is not None:
            return prompt
        prompt = PromptTemplate(
            prompt_key="subjective_semantic",
            version="v1",
            template_text=SUBJECTIVE_SEMANTIC_PROMPT_V1.strip(),
            output_schema_json={"top_level": "items"},
        )
        session.add(prompt)
        session.flush()
        return prompt

    @staticmethod
    def _pipeline_definition(session) -> PipelineDefinition:
        pipeline = session.scalar(
            select(PipelineDefinition)
            .where(PipelineDefinition.pipeline_key == "analysis_object_semantic_v1")
            .limit(1)
        )
        if pipeline is not None:
            return pipeline
        pipeline = PipelineDefinition(
            pipeline_key="analysis_object_semantic_v1",
            display_name="分析对象主观题语义分析 V1",
            definition_json={"nodes": ["subjective_llm_semantic"]},
        )
        session.add(pipeline)
        session.flush()
        session.add(
            PipelineNodeDefinition(
                pipeline_id=pipeline.id,
                node_key="subjective_llm_semantic",
                definition_json={"ordinal": 1},
            )
        )
        session.flush()
        return pipeline
