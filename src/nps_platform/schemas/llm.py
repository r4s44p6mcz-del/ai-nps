from __future__ import annotations

from pydantic import BaseModel, Field


class LlmTaskInput(BaseModel):
    task_key: str
    period_key: str
    sheet_name: str
    question_name: str
    texts: list[str]
    prompt_template: str
    model_params: dict = Field(default_factory=dict)


class SemanticItem(BaseModel):
    text: str
    theme: str
    subtheme: str
    affected_object: str
    journey_stage: str
    sentiment: str
    severity: str
    user_need: str
    evidence_span: str
    suggested_action_seed: str
    confidence: float
    taxonomy_status: str


class LlmSemanticOutput(BaseModel):
    model_id: str
    prompt_version: str
    run_id: str
    items: list[SemanticItem]
