from uuid import uuid4

from sqlalchemy import Float, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from nps_platform.db import Base


class AnalysisPeriod(Base):
    __tablename__ = "analysis_period"
    __table_args__ = {"schema": "semantic"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    period_key: Mapped[str] = mapped_column(String(32), nullable=False, unique=True)
    display_name: Mapped[str] = mapped_column(String(128), nullable=False)


class AnalysisSubject(Base):
    __tablename__ = "analysis_subject"
    __table_args__ = {"schema": "semantic"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    subject_type: Mapped[str] = mapped_column(String(64), nullable=False)
    natural_key: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    payload_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)


class AnswerBundle(Base):
    __tablename__ = "answer_bundle"
    __table_args__ = {"schema": "semantic"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    analysis_subject_id: Mapped[str] = mapped_column(
        ForeignKey("semantic.analysis_subject.id"), nullable=False
    )
    question_node_id: Mapped[str] = mapped_column(ForeignKey("core.question_node.id"), nullable=False)
    payload_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)


class MetricDefinition(Base):
    __tablename__ = "metric_definition"
    __table_args__ = {"schema": "semantic"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    metric_key: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    display_name: Mapped[str] = mapped_column(Text, nullable=False)
    formula_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)


class AnalysisNode(Base):
    __tablename__ = "analysis_node"
    __table_args__ = {"schema": "semantic"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    node_type: Mapped[str] = mapped_column(String(64), nullable=False)
    natural_key: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    display_name: Mapped[str] = mapped_column(Text, nullable=False)
    payload_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    status: Mapped[str] = mapped_column(String(64), default="active", nullable=False)


class AnalysisEdge(Base):
    __tablename__ = "analysis_edge"
    __table_args__ = {"schema": "semantic"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    source_node_id: Mapped[str] = mapped_column(ForeignKey("semantic.analysis_node.id"), nullable=False)
    target_node_id: Mapped[str] = mapped_column(ForeignKey("semantic.analysis_node.id"), nullable=False)
    edge_type: Mapped[str] = mapped_column(String(64), nullable=False)
    weight: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    method: Mapped[str] = mapped_column(String(128), nullable=False)
    evidence_summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    payload_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
