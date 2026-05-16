from uuid import uuid4

from sqlalchemy import Float, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from nps_platform.db import Base


class MetricResult(Base):
    __tablename__ = "metric_result"
    __table_args__ = {"schema": "analytics"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    analysis_subject_id: Mapped[str] = mapped_column(
        ForeignKey("semantic.analysis_subject.id"), nullable=False
    )
    metric_key: Mapped[str] = mapped_column(String(128), nullable=False)
    value: Mapped[float] = mapped_column(Float, nullable=False)
    payload_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)


class SegmentComparisonResult(Base):
    __tablename__ = "segment_comparison_result"
    __table_args__ = {"schema": "analytics"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    analysis_subject_id: Mapped[str] = mapped_column(
        ForeignKey("semantic.analysis_subject.id"), nullable=False
    )
    segment_key: Mapped[str] = mapped_column(String(128), nullable=False)
    payload_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)


class DriverModelResult(Base):
    __tablename__ = "driver_model_result"
    __table_args__ = {"schema": "analytics"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    analysis_subject_id: Mapped[str] = mapped_column(
        ForeignKey("semantic.analysis_subject.id"), nullable=False
    )
    model_key: Mapped[str] = mapped_column(String(128), nullable=False)
    payload_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)


class CausalModelResult(Base):
    __tablename__ = "causal_model_result"
    __table_args__ = {"schema": "analytics"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    analysis_subject_id: Mapped[str] = mapped_column(
        ForeignKey("semantic.analysis_subject.id"), nullable=False
    )
    model_key: Mapped[str] = mapped_column(String(128), nullable=False)
    payload_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)


class ShapResult(Base):
    __tablename__ = "shap_result"
    __table_args__ = {"schema": "analytics"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    model_result_id: Mapped[str] = mapped_column(
        ForeignKey("analytics.driver_model_result.id"), nullable=False
    )
    payload_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)


class CollinearityDiagnostic(Base):
    __tablename__ = "collinearity_diagnostic"
    __table_args__ = {"schema": "analytics"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    analysis_subject_id: Mapped[str] = mapped_column(
        ForeignKey("semantic.analysis_subject.id"), nullable=False
    )
    payload_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)


class ThemeDriftResult(Base):
    __tablename__ = "theme_drift_result"
    __table_args__ = {"schema": "analytics"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    analysis_subject_id: Mapped[str] = mapped_column(
        ForeignKey("semantic.analysis_subject.id"), nullable=False
    )
    payload_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)


class EvidenceItem(Base):
    __tablename__ = "evidence_item"
    __table_args__ = {"schema": "analytics"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    analysis_subject_id: Mapped[str] = mapped_column(
        ForeignKey("semantic.analysis_subject.id"), nullable=False
    )
    evidence_type: Mapped[str] = mapped_column(String(64), nullable=False)
    support_status: Mapped[str] = mapped_column(String(64), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    payload_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)


class IssueCandidate(Base):
    __tablename__ = "issue_candidate"
    __table_args__ = {"schema": "analytics"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    analysis_subject_id: Mapped[str] = mapped_column(
        ForeignKey("semantic.analysis_subject.id"), nullable=False
    )
    title: Mapped[str] = mapped_column(Text, nullable=False)
    payload_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)


class IssueCard(Base):
    __tablename__ = "issue_card"
    __table_args__ = {"schema": "analytics"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    issue_candidate_id: Mapped[str] = mapped_column(
        ForeignKey("analytics.issue_candidate.id"), nullable=False
    )
    title: Mapped[str] = mapped_column(Text, nullable=False)
    card_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)


class IssueCardEvidence(Base):
    __tablename__ = "issue_card_evidence"
    __table_args__ = {"schema": "analytics"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    issue_card_id: Mapped[str] = mapped_column(ForeignKey("analytics.issue_card.id"), nullable=False)
    evidence_item_id: Mapped[str] = mapped_column(
        ForeignKey("analytics.evidence_item.id"), nullable=False
    )


class KpiDefinition(Base):
    __tablename__ = "kpi_definition"
    __table_args__ = {"schema": "analytics"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    kpi_key: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    display_name: Mapped[str] = mapped_column(Text, nullable=False)
    definition_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)


class KpiObservation(Base):
    __tablename__ = "kpi_observation"
    __table_args__ = {"schema": "analytics"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    kpi_id: Mapped[str] = mapped_column(ForeignKey("analytics.kpi_definition.id"), nullable=False)
    period_key: Mapped[str] = mapped_column(String(32), nullable=False)
    value: Mapped[float] = mapped_column(Float, nullable=False)
    payload_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
