from datetime import datetime
from uuid import uuid4

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy import text as sa_text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from nps_platform.db import Base


class SurveyVersion(Base):
    __tablename__ = "survey_version"
    __table_args__ = {"schema": "core"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    import_sheet_id: Mapped[str] = mapped_column(ForeignKey("raw.import_sheet.id"), nullable=False)
    version_key: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    period_key: Mapped[str] = mapped_column(String(32), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)


class QuestionNode(Base):
    __tablename__ = "question_node"
    __table_args__ = (
        UniqueConstraint("survey_version_id", "source_column", name="uq_question_node_version_column"),
        {"schema": "core"},
    )

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    survey_version_id: Mapped[str] = mapped_column(ForeignKey("core.survey_version.id"), nullable=False)
    source_column: Mapped[str] = mapped_column(Text, nullable=False)
    display_name: Mapped[str] = mapped_column(Text, nullable=False)
    module: Mapped[str] = mapped_column(String(128), nullable=False)
    question_type: Mapped[str] = mapped_column(String(64), nullable=False)
    is_score: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_open_text: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    ordinal: Mapped[int] = mapped_column(Integer, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    evidence_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    analysis_level: Mapped[str] = mapped_column(
        String(64),
        default="question",
        server_default="question",
        nullable=False,
    )
    parent_question_id: Mapped[str | None] = mapped_column(
        ForeignKey("core.question_node.id", name="fk_question_node_parent_question_id")
    )
    comparable_group: Mapped[str | None] = mapped_column(String(128))
    business_domain: Mapped[str | None] = mapped_column(String(128))
    survey_path_json: Mapped[list] = mapped_column(
        JSONB,
        default=list,
        server_default=sa_text("'[]'::jsonb"),
        nullable=False,
    )


class QuestionOption(Base):
    __tablename__ = "question_option"
    __table_args__ = (
        UniqueConstraint("question_node_id", "option_value", name="uq_question_option_node_value"),
        {"schema": "core"},
    )

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    question_node_id: Mapped[str] = mapped_column(ForeignKey("core.question_node.id"), nullable=False)
    option_value: Mapped[str] = mapped_column(Text, nullable=False)
    option_label: Mapped[str] = mapped_column(Text, nullable=False)
    ordinal: Mapped[int] = mapped_column(Integer, nullable=False)


class QuestionEdge(Base):
    __tablename__ = "question_edge"
    __table_args__ = {"schema": "core"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    survey_version_id: Mapped[str] = mapped_column(ForeignKey("core.survey_version.id"), nullable=False)
    source_question_id: Mapped[str] = mapped_column(ForeignKey("core.question_node.id"), nullable=False)
    target_question_id: Mapped[str] = mapped_column(ForeignKey("core.question_node.id"), nullable=False)
    edge_type: Mapped[str] = mapped_column(String(64), nullable=False)
    condition_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)


class SurveyQuestionLink(Base):
    __tablename__ = "survey_question_link"
    __table_args__ = (
        UniqueConstraint(
            "source_question_id",
            "target_question_id",
            "link_type",
            name="uq_survey_question_link_source_target_type",
        ),
        Index("ix_survey_question_link_target", "target_question_id"),
        {"schema": "core"},
    )

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    source_question_id: Mapped[str] = mapped_column(ForeignKey("core.question_node.id"), nullable=False)
    target_question_id: Mapped[str] = mapped_column(ForeignKey("core.question_node.id"), nullable=False)
    link_type: Mapped[str] = mapped_column(String(64), nullable=False)
    confidence: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    evidence_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)


class ColumnMapping(Base):
    __tablename__ = "column_mapping"
    __table_args__ = {"schema": "core"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    survey_version_id: Mapped[str] = mapped_column(ForeignKey("core.survey_version.id"), nullable=False)
    raw_column_id: Mapped[str] = mapped_column(ForeignKey("raw.excel_column.id"), nullable=False)
    question_node_id: Mapped[str] = mapped_column(ForeignKey("core.question_node.id"), nullable=False)
    answer_kind: Mapped[str] = mapped_column(String(64), nullable=False)


class Respondent(Base):
    __tablename__ = "respondent"
    __table_args__ = {"schema": "core"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    natural_key: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    attributes_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)


class Response(Base):
    __tablename__ = "response"
    __table_args__ = {"schema": "core"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    survey_version_id: Mapped[str] = mapped_column(ForeignKey("core.survey_version.id"), nullable=False)
    raw_row_id: Mapped[str] = mapped_column(ForeignKey("raw.excel_row.id"), nullable=False)
    respondent_id: Mapped[str | None] = mapped_column(ForeignKey("core.respondent.id"))
    source_id: Mapped[str | None] = mapped_column(String(255))
    attributes_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)


class AnswerScore(Base):
    __tablename__ = "answer_score"
    __table_args__ = {"schema": "core"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    response_id: Mapped[str] = mapped_column(ForeignKey("core.response.id"), nullable=False)
    question_node_id: Mapped[str] = mapped_column(ForeignKey("core.question_node.id"), nullable=False)
    score_value: Mapped[float] = mapped_column(Float, nullable=False)


class AnswerChoice(Base):
    __tablename__ = "answer_choice"
    __table_args__ = {"schema": "core"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    response_id: Mapped[str] = mapped_column(ForeignKey("core.response.id"), nullable=False)
    question_node_id: Mapped[str] = mapped_column(ForeignKey("core.question_node.id"), nullable=False)
    option_value: Mapped[str] = mapped_column(Text, nullable=False)
    raw_value: Mapped[str] = mapped_column(Text, nullable=False)


class AnswerText(Base):
    __tablename__ = "answer_text"
    __table_args__ = {"schema": "core"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    response_id: Mapped[str] = mapped_column(ForeignKey("core.response.id"), nullable=False)
    question_node_id: Mapped[str] = mapped_column(ForeignKey("core.question_node.id"), nullable=False)
    text_value: Mapped[str] = mapped_column(Text, nullable=False)


class ResponseNodeState(Base):
    __tablename__ = "response_node_state"
    __table_args__ = {"schema": "core"}

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    response_id: Mapped[str] = mapped_column(ForeignKey("core.response.id"), nullable=False)
    question_node_id: Mapped[str] = mapped_column(ForeignKey("core.question_node.id"), nullable=False)
    state: Mapped[str] = mapped_column(String(64), nullable=False)
