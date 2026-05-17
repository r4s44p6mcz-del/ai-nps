from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from nps_platform.db import Base

SCHEMA = "nps_business"


def _uuid() -> str:
    return str(uuid4())


def _utc_now() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


class BusinessModel(Base):
    __tablename__ = "business_model"
    __table_args__ = {"schema": SCHEMA}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=_uuid)
    model_key: Mapped[str] = mapped_column(String(128), nullable=False)
    version: Mapped[str] = mapped_column(String(64), nullable=False)
    source_sheet_name: Mapped[str] = mapped_column(Text, nullable=False)
    config_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utc_now, nullable=False)


class AttributeField(Base):
    __tablename__ = "attribute_field"
    __table_args__ = (
        Index("ix_attribute_field_model_code", "model_id", "attribute_code", unique=True),
        {"schema": SCHEMA},
    )

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=_uuid)
    model_id: Mapped[str] = mapped_column(
        ForeignKey(f"{SCHEMA}.business_model.id"),
        nullable=False,
    )
    attribute_code: Mapped[str] = mapped_column(String(128), nullable=False)
    attribute_group: Mapped[str] = mapped_column(String(64), nullable=False)
    target_column: Mapped[str] = mapped_column(String(128), nullable=False)
    source_column_letter: Mapped[str] = mapped_column(String(16), nullable=False)
    source_column_index: Mapped[int] = mapped_column(Integer, nullable=False)
    source_column_name: Mapped[str] = mapped_column(Text, nullable=False)
    parser_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    privacy_level: Mapped[str] = mapped_column(String(64), default="public", nullable=False)
    is_high_cardinality: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    ordinal: Mapped[int] = mapped_column(Integer, nullable=False)


class BusinessGroup(Base):
    __tablename__ = "business_group"
    __table_args__ = (
        Index("ix_business_group_model_code", "model_id", "group_code", unique=True),
        Index("ix_business_group_kind", "group_kind"),
        Index("ix_business_group_parent", "parent_group_id"),
        {"schema": SCHEMA},
    )

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=_uuid)
    model_id: Mapped[str] = mapped_column(ForeignKey(f"{SCHEMA}.business_model.id"), nullable=False)
    group_code: Mapped[str] = mapped_column(String(128), nullable=False)
    group_kind: Mapped[str] = mapped_column(String(64), nullable=False)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    business_domain: Mapped[str] = mapped_column(String(128), nullable=False)
    parent_group_id: Mapped[str | None] = mapped_column(
        ForeignKey(f"{SCHEMA}.business_group.id")
    )
    parent_group_code: Mapped[str | None] = mapped_column(String(128))
    group_path_json: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    depth: Mapped[int] = mapped_column(Integer, nullable=False)
    ordinal: Mapped[int] = mapped_column(Integer, nullable=False)
    materialization_rule_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)


class GroupField(Base):
    __tablename__ = "group_field"
    __table_args__ = (
        Index("ix_group_field_model_code", "model_id", "field_code", unique=True),
        Index("ix_group_field_group", "group_id"),
        {"schema": SCHEMA},
    )

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=_uuid)
    model_id: Mapped[str] = mapped_column(
        ForeignKey(f"{SCHEMA}.business_model.id"),
        nullable=False,
    )
    group_id: Mapped[str] = mapped_column(
        ForeignKey(f"{SCHEMA}.business_group.id"),
        nullable=False,
    )
    field_code: Mapped[str] = mapped_column(String(128), nullable=False)
    field_collection: Mapped[str] = mapped_column(String(64), nullable=False)
    field_role: Mapped[str] = mapped_column(String(128), nullable=False)
    question_intent: Mapped[str | None] = mapped_column(String(128))
    answer_type: Mapped[str] = mapped_column(String(64), nullable=False)
    source_sheet_name: Mapped[str] = mapped_column(Text, nullable=False)
    source_column_letter: Mapped[str] = mapped_column(String(16), nullable=False)
    source_column_index: Mapped[int] = mapped_column(Integer, nullable=False)
    source_column_name: Mapped[str] = mapped_column(Text, nullable=False)
    parser_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    semantic_boundary_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    ordinal: Mapped[int] = mapped_column(Integer, nullable=False)


class FieldOption(Base):
    __tablename__ = "field_option"
    __table_args__ = (
        Index("ix_field_option_field_code", "field_id", "option_code", unique=True),
        {"schema": SCHEMA},
    )

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=_uuid)
    field_id: Mapped[str] = mapped_column(
        ForeignKey(f"{SCHEMA}.group_field.id"),
        nullable=False,
    )
    option_code: Mapped[str] = mapped_column(String(160), nullable=False)
    raw_option_value: Mapped[str] = mapped_column(Text, nullable=False)
    normalized_option_value: Mapped[str] = mapped_column(Text, nullable=False)
    display_label: Mapped[str] = mapped_column(Text, nullable=False)
    taxonomy_code: Mapped[str | None] = mapped_column(String(160))
    is_other: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    ordinal: Mapped[int] = mapped_column(Integer, nullable=False)


class RouteRule(Base):
    __tablename__ = "route_rule"
    __table_args__ = (
        Index("ix_route_rule_model_code", "model_id", "rule_code", unique=True),
        {"schema": SCHEMA},
    )

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=_uuid)
    model_id: Mapped[str] = mapped_column(
        ForeignKey(f"{SCHEMA}.business_model.id"),
        nullable=False,
    )
    owner_group_id: Mapped[str] = mapped_column(
        ForeignKey(f"{SCHEMA}.business_group.id"),
        nullable=False,
    )
    source_field_id: Mapped[str] = mapped_column(
        ForeignKey(f"{SCHEMA}.group_field.id"),
        nullable=False,
    )
    rule_code: Mapped[str] = mapped_column(String(160), nullable=False)
    survey_version_scope: Mapped[str | None] = mapped_column(String(160))
    effective_from: Mapped[datetime | None] = mapped_column(DateTime)
    effective_to: Mapped[datetime | None] = mapped_column(DateTime)
    condition_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    evidence_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)


class RouteRuleTarget(Base):
    __tablename__ = "route_rule_target"
    __table_args__ = {"schema": SCHEMA}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=_uuid)
    route_rule_id: Mapped[str] = mapped_column(
        ForeignKey(f"{SCHEMA}.route_rule.id"),
        nullable=False,
    )
    target_group_id: Mapped[str] = mapped_column(
        ForeignKey(f"{SCHEMA}.business_group.id"),
        nullable=False,
    )
    effect: Mapped[str] = mapped_column(String(64), nullable=False)
    state_reason_code: Mapped[str | None] = mapped_column(String(160))


class BusinessResponse(Base):
    __tablename__ = "response"
    __table_args__ = (
        Index("ix_business_response_dispatch_id", "survey_dispatch_id", unique=True),
        {"schema": SCHEMA},
    )

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=_uuid)
    survey_dispatch_id: Mapped[str] = mapped_column(String(255), nullable=False)
    source_file_name: Mapped[str] = mapped_column(Text, nullable=False)
    source_file_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    source_sheet_name: Mapped[str] = mapped_column(Text, nullable=False)
    source_row_no: Mapped[int] = mapped_column(Integer, nullable=False)
    raw_payload_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)


class ResponseAttribute(Base):
    __tablename__ = "response_attribute"
    __table_args__ = (
        Index("ix_response_attribute_month", "submitted_month"),
        {"schema": SCHEMA},
    )

    response_id: Mapped[str] = mapped_column(
        ForeignKey(f"{SCHEMA}.response.id"),
        primary_key=True,
    )
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime)
    submitted_month: Mapped[str] = mapped_column(String(32), nullable=False)
    triggered_at: Mapped[datetime | None] = mapped_column(DateTime)
    answer_duration_seconds: Mapped[float | None] = mapped_column(Float)
    ip_address: Mapped[str | None] = mapped_column(Text)
    platform_type: Mapped[str | None] = mapped_column(String(64))
    region: Mapped[str | None] = mapped_column(String(128))
    city: Mapped[str | None] = mapped_column(String(128))
    store: Mapped[str | None] = mapped_column(Text)
    vehicle_model: Mapped[str | None] = mapped_column(String(128))
    gender: Mapped[str | None] = mapped_column(String(64))
    age: Mapped[int | None] = mapped_column(Integer)
    customer_number: Mapped[str | None] = mapped_column(String(255))
    raw_attributes_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)


class ResponseGroupState(Base):
    __tablename__ = "response_group_state"
    __table_args__ = (
        Index("ix_response_group_state_group", "group_id"),
        Index("ix_response_group_state_response_group", "response_id", "group_id", unique=True),
        {"schema": SCHEMA},
    )

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=_uuid)
    response_id: Mapped[str] = mapped_column(
        ForeignKey(f"{SCHEMA}.response.id"),
        nullable=False,
    )
    group_id: Mapped[str] = mapped_column(
        ForeignKey(f"{SCHEMA}.business_group.id"),
        nullable=False,
    )
    reach_state: Mapped[str] = mapped_column(String(64), nullable=False)
    answer_state: Mapped[str] = mapped_column(String(64), nullable=False)
    trigger_rule_id: Mapped[str | None] = mapped_column(
        ForeignKey(f"{SCHEMA}.route_rule.id")
    )
    reason_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)


class ResponseFieldState(Base):
    __tablename__ = "response_field_state"
    __table_args__ = (
        Index("ix_response_field_state_response_field", "response_id", "field_id", unique=True),
        {"schema": SCHEMA},
    )

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=_uuid)
    response_id: Mapped[str] = mapped_column(
        ForeignKey(f"{SCHEMA}.response.id"),
        nullable=False,
    )
    field_id: Mapped[str] = mapped_column(
        ForeignKey(f"{SCHEMA}.group_field.id"),
        nullable=False,
    )
    state: Mapped[str] = mapped_column(String(64), nullable=False)
    reason_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)


class Answer(Base):
    __tablename__ = "answer"
    __table_args__ = (
        Index("ix_answer_field", "field_id"),
        Index("ix_answer_response_field", "response_id", "field_id"),
        {"schema": SCHEMA},
    )

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=_uuid)
    response_id: Mapped[str] = mapped_column(
        ForeignKey(f"{SCHEMA}.response.id"),
        nullable=False,
    )
    group_id: Mapped[str] = mapped_column(
        ForeignKey(f"{SCHEMA}.business_group.id"),
        nullable=False,
    )
    field_id: Mapped[str] = mapped_column(
        ForeignKey(f"{SCHEMA}.group_field.id"),
        nullable=False,
    )
    answer_type: Mapped[str] = mapped_column(String(64), nullable=False)
    raw_value: Mapped[str] = mapped_column(Text, nullable=False)
    normalized_value: Mapped[str | None] = mapped_column(Text)
    numeric_value: Mapped[float | None] = mapped_column(Float)
    text_value: Mapped[str | None] = mapped_column(Text)
    single_option_id: Mapped[str | None] = mapped_column(
        ForeignKey(f"{SCHEMA}.field_option.id")
    )


class AnswerChoiceItem(Base):
    __tablename__ = "answer_choice_item"
    __table_args__ = {"schema": SCHEMA}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=_uuid)
    answer_id: Mapped[str] = mapped_column(
        ForeignKey(f"{SCHEMA}.answer.id"),
        nullable=False,
    )
    option_id: Mapped[str] = mapped_column(
        ForeignKey(f"{SCHEMA}.field_option.id"),
        nullable=False,
    )
    raw_option_value: Mapped[str] = mapped_column(Text, nullable=False)
    normalized_option_value: Mapped[str] = mapped_column(Text, nullable=False)
    ordinal: Mapped[int] = mapped_column(Integer, nullable=False)
