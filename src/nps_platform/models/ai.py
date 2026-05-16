from datetime import datetime
from uuid import uuid4

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from nps_platform.db import Base


class ModelRegistry(Base):
    __tablename__ = "model_registry"
    __table_args__ = {"schema": "ai"}

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        primary_key=True,
        default=lambda: str(uuid4()),
    )
    provider: Mapped[str] = mapped_column(String(64), nullable=False)
    model_name: Mapped[str] = mapped_column(String(128), nullable=False)
    capability_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)


class PromptTemplate(Base):
    __tablename__ = "prompt_template"
    __table_args__ = {"schema": "ai"}

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        primary_key=True,
        default=lambda: str(uuid4()),
    )
    prompt_key: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    version: Mapped[str] = mapped_column(String(32), nullable=False)
    template_text: Mapped[str] = mapped_column(Text, nullable=False)
    output_schema_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)


class PipelineDefinition(Base):
    __tablename__ = "pipeline_definition"
    __table_args__ = {"schema": "ai"}

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        primary_key=True,
        default=lambda: str(uuid4()),
    )
    pipeline_key: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    display_name: Mapped[str] = mapped_column(Text, nullable=False)
    definition_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)


class PipelineNodeDefinition(Base):
    __tablename__ = "pipeline_node_definition"
    __table_args__ = {"schema": "ai"}

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        primary_key=True,
        default=lambda: str(uuid4()),
    )
    pipeline_id: Mapped[str] = mapped_column(
        ForeignKey("ai.pipeline_definition.id"),
        nullable=False,
    )
    node_key: Mapped[str] = mapped_column(String(128), nullable=False)
    definition_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)


class PipelineRun(Base):
    __tablename__ = "pipeline_run"
    __table_args__ = {"schema": "ai"}

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        primary_key=True,
        default=lambda: str(uuid4()),
    )
    pipeline_id: Mapped[str] = mapped_column(
        ForeignKey("ai.pipeline_definition.id"),
        nullable=False,
    )
    status: Mapped[str] = mapped_column(String(64), nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)


class PipelineNodeRun(Base):
    __tablename__ = "pipeline_node_run"
    __table_args__ = {"schema": "ai"}

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        primary_key=True,
        default=lambda: str(uuid4()),
    )
    pipeline_run_id: Mapped[str] = mapped_column(ForeignKey("ai.pipeline_run.id"), nullable=False)
    node_key: Mapped[str] = mapped_column(String(128), nullable=False)
    status: Mapped[str] = mapped_column(String(64), nullable=False)
    payload_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)


class LlmTask(Base):
    __tablename__ = "llm_task"
    __table_args__ = {"schema": "ai"}

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        primary_key=True,
        default=lambda: str(uuid4()),
    )
    pipeline_node_run_id: Mapped[str | None] = mapped_column(ForeignKey("ai.pipeline_node_run.id"))
    task_key: Mapped[str] = mapped_column(String(255), nullable=False)
    input_scope_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    prompt_template_id: Mapped[str | None] = mapped_column(ForeignKey("ai.prompt_template.id"))
    model_id: Mapped[str | None] = mapped_column(ForeignKey("ai.model_registry.id"))
    max_concurrency: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    batch_size: Mapped[int] = mapped_column(Integer, default=80, nullable=False)
    status: Mapped[str] = mapped_column(String(64), nullable=False)


class LlmRawOutput(Base):
    __tablename__ = "llm_raw_output"
    __table_args__ = {"schema": "ai"}

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        primary_key=True,
        default=lambda: str(uuid4()),
    )
    llm_task_id: Mapped[str] = mapped_column(ForeignKey("ai.llm_task.id"), nullable=False)
    raw_input_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    raw_output_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    latency_ms: Mapped[float] = mapped_column(Float, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)


class SemanticExtraction(Base):
    __tablename__ = "semantic_extraction"
    __table_args__ = {"schema": "ai"}

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        primary_key=True,
        default=lambda: str(uuid4()),
    )
    llm_raw_output_id: Mapped[str] = mapped_column(
        ForeignKey("ai.llm_raw_output.id"),
        nullable=False,
    )
    answer_text_id: Mapped[str | None] = mapped_column(ForeignKey("core.answer_text.id"))
    extraction_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)


class PromptRevision(Base):
    __tablename__ = "prompt_revision"
    __table_args__ = {"schema": "ai"}

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        primary_key=True,
        default=lambda: str(uuid4()),
    )
    prompt_template_id: Mapped[str] = mapped_column(
        ForeignKey("ai.prompt_template.id"),
        nullable=False,
    )
    revision_note: Mapped[str] = mapped_column(Text, nullable=False)
    payload_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)


class HumanOverride(Base):
    __tablename__ = "human_override"
    __table_args__ = {"schema": "ai"}

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        primary_key=True,
        default=lambda: str(uuid4()),
    )
    target_table: Mapped[str] = mapped_column(String(128), nullable=False)
    target_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    override_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
