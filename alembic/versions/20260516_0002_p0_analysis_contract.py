"""add p0 analysis contract

Revision ID: 20260516_0002
Revises: 20260515_0001
Create Date: 2026-05-16
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "20260516_0002"
down_revision = "20260515_0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "question_node",
        sa.Column("analysis_level", sa.String(length=64), nullable=False, server_default="question"),
        schema="core",
    )
    op.add_column(
        "question_node",
        sa.Column("parent_question_id", postgresql.UUID(as_uuid=False), nullable=True),
        schema="core",
    )
    op.add_column(
        "question_node",
        sa.Column("comparable_group", sa.String(length=128), nullable=True),
        schema="core",
    )
    op.add_column(
        "question_node",
        sa.Column("business_domain", sa.String(length=128), nullable=True),
        schema="core",
    )
    op.add_column(
        "question_node",
        sa.Column(
            "survey_path_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        schema="core",
    )
    op.create_foreign_key(
        "fk_question_node_parent_question_id",
        "question_node",
        "question_node",
        ["parent_question_id"],
        ["id"],
        source_schema="core",
        referent_schema="core",
    )
    op.create_table(
        "survey_question_link",
        sa.Column("id", postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column("source_question_id", postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column("target_question_id", postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column("link_type", sa.String(length=64), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("evidence_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.ForeignKeyConstraint(["source_question_id"], ["core.question_node.id"]),
        sa.ForeignKeyConstraint(["target_question_id"], ["core.question_node.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "source_question_id",
            "target_question_id",
            "link_type",
            name="uq_survey_question_link_source_target_type",
        ),
        schema="core",
    )
    op.create_index(
        "ix_survey_question_link_target",
        "survey_question_link",
        ["target_question_id"],
        schema="core",
    )


def downgrade() -> None:
    op.drop_index("ix_survey_question_link_target", table_name="survey_question_link", schema="core")
    op.drop_table("survey_question_link", schema="core")
    op.drop_constraint(
        "fk_question_node_parent_question_id",
        "question_node",
        schema="core",
        type_="foreignkey",
    )
    op.drop_column("question_node", "survey_path_json", schema="core")
    op.drop_column("question_node", "business_domain", schema="core")
    op.drop_column("question_node", "comparable_group", schema="core")
    op.drop_column("question_node", "parent_question_id", schema="core")
    op.drop_column("question_node", "analysis_level", schema="core")
