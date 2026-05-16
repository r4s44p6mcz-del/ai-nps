from __future__ import annotations

from sqlalchemy import select

from nps_platform.db import make_session_factory
from nps_platform.models.ai import (
    LlmRawOutput,
    LlmTask,
    ModelRegistry,
    PipelineNodeRun,
    PromptTemplate,
)
from nps_platform.schemas.workbench import HarnessTraceDetail


class ModelRunService:
    def __init__(self, database_url: str):
        self.session_factory = make_session_factory(database_url)

    def get_harness_trace(self, task_id: str) -> HarnessTraceDetail:
        with self.session_factory() as session:
            task = session.get(LlmTask, task_id)
            if task is None:
                raise ValueError(f"Unknown LLM task: {task_id}")

            model = (
                session.get(ModelRegistry, task.model_id)
                if task.model_id is not None
                else None
            )
            prompt = (
                session.get(PromptTemplate, task.prompt_template_id)
                if task.prompt_template_id is not None
                else None
            )
            node_run = (
                session.get(PipelineNodeRun, task.pipeline_node_run_id)
                if task.pipeline_node_run_id is not None
                else None
            )
            raw_output = session.scalars(
                select(LlmRawOutput).where(LlmRawOutput.llm_task_id == task.id)
            ).first()

            input_scope = {
                **task.input_scope_json,
                "max_concurrency": task.max_concurrency,
                "batch_size": task.batch_size,
            }

            return HarnessTraceDetail(
                run_id=node_run.pipeline_run_id if node_run else None,
                task_id=task.id,
                tool_key=node_run.node_key if node_run else task.task_key,
                model_provider=model.provider if model else None,
                model_name=model.model_name if model else None,
                prompt_template=prompt.template_text if prompt else None,
                input_scope=input_scope,
                raw_input=raw_output.raw_input_json if raw_output else None,
                raw_output=raw_output.raw_output_json if raw_output else None,
                parsed_output=raw_output.raw_output_json if raw_output else None,
                transparent_fields=[
                    "input_scope",
                    "prompt_template",
                    "model_provider",
                    "model_name",
                    "max_concurrency",
                    "batch_size",
                    "raw_input",
                    "raw_output",
                    "parsed_output",
                ],
                can_rerun=True,
            )
