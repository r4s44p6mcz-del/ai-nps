from __future__ import annotations

from typing import Any

from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str


class SurveyNode(BaseModel):
    id: str
    label: str


class SurveyEdge(BaseModel):
    source: str
    target: str
    label: str


class SurveyPathResponse(BaseModel):
    nodes: list[SurveyNode]
    edges: list[SurveyEdge]


class AnalysisDemoResponse(BaseModel):
    period_key: str
    subject: str
    metrics: dict[str, Any]
    llm: dict[str, Any]
    evidence_matrix: list[dict[str, Any]]
    issue_card: dict[str, Any]


class AiHarnessDemoResponse(BaseModel):
    llm_unit: str
    default_provider: str
    model_name: str
    base_url: str | None = None
    api_key_configured: bool = False
    max_concurrency: int
    batch_size: int
    transparent_fields: list[str]
