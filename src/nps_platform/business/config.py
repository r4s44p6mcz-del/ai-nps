from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, ConfigDict, Field


class BusinessModelConfig(BaseModel):
    model_key: str
    version: str
    source_sheet_name: str


class IdentityFieldConfig(BaseModel):
    source_column_letter: str
    source_column_name: str
    required: bool = True
    unique: bool = True


class AttributeFieldConfig(BaseModel):
    source_column_letter: str = Field(alias="column")
    source_column_name: str | None = None
    parser: str = "text"
    privacy_level: str = "public"
    high_cardinality: bool = False
    nullable: bool = False
    primary_period: bool = False

    model_config = ConfigDict(populate_by_name=True)


class GroupFieldConfig(BaseModel):
    field_code: str
    field_collection: str
    field_role: str
    question_intent: str | None = None
    answer_type: str
    source_column_letter: str = Field(alias="column")
    source_column_name: str | None = None
    parser: dict[str, Any] = Field(default_factory=dict)
    semantic_boundary: dict[str, Any] = Field(default_factory=dict)
    effective_from: str | None = None
    effective_to: str | None = None
    ordinal: int | None = None

    model_config = ConfigDict(populate_by_name=True)


class BusinessGroupConfig(BaseModel):
    group_code: str
    name: str
    group_kind: str
    business_domain: str
    parent_group_code: str | None = None
    materialization_rule: dict[str, Any] = Field(default_factory=dict)
    fields: list[GroupFieldConfig] = Field(default_factory=list)
    ordinal: int | None = None


class RouteRuleConfig(BaseModel):
    rule_code: str
    owner_group: str
    source_field: str
    condition: dict[str, Any]
    trigger: list[str] = Field(default_factory=list)
    skip: list[str] = Field(default_factory=list)
    survey_version_scope: str | None = None
    effective_from: str | None = None
    effective_to: str | None = None
    confidence: float = 1.0
    evidence: dict[str, Any] = Field(default_factory=dict)


class BusinessConfig(BaseModel):
    model: BusinessModelConfig
    identity: dict[str, IdentityFieldConfig]
    attributes: dict[str, dict[str, AttributeFieldConfig]]
    groups: list[BusinessGroupConfig]
    routes: list[RouteRuleConfig] = Field(default_factory=list)


def load_business_config(path: Path) -> BusinessConfig:
    payload = yaml.safe_load(path.read_text(encoding="utf-8"))
    return BusinessConfig.model_validate(payload)


def business_config_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()
