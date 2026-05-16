from __future__ import annotations

from nps_platform.llm.prompts import SUBJECTIVE_SEMANTIC_PROMPT_V1
from nps_platform.schemas.llm import LlmTaskInput


def build_subjective_question_task(
    period_key: str,
    sheet_name: str,
    question_name: str,
    texts: list[str],
) -> LlmTaskInput:
    return LlmTaskInput(
        task_key=f"{period_key}:{sheet_name}:{question_name}",
        period_key=period_key,
        sheet_name=sheet_name,
        question_name=question_name,
        texts=texts,
        prompt_template=SUBJECTIVE_SEMANTIC_PROMPT_V1,
        model_params={"temperature": 0, "max_concurrency": 2, "batch_size": 80},
    )
