"""add p0 analysis contract

Revision ID: 20260516_0002
Revises: 20260515_0001
Create Date: 2026-05-16
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from sqlalchemy.engine.reflection import Inspector

revision = "20260516_0002"
down_revision = "20260515_0001"
branch_labels = None
depends_on = None

SCHEMA = "core"
QUESTION_NODE_TABLE = "question_node"
SURVEY_QUESTION_LINK_TABLE = "survey_question_link"
QUESTION_NODE_PARENT_FK = "fk_question_node_parent_question_id"
SURVEY_QUESTION_LINK_TARGET_INDEX = "ix_survey_question_link_target"


def _inspector() -> Inspector:
    return sa.inspect(op.get_bind())


def _table_exists(inspector: Inspector, table_name: str) -> bool:
    return table_name in inspector.get_table_names(schema=SCHEMA)


def _column_names(inspector: Inspector, table_name: str) -> set[str]:
    if not _table_exists(inspector, table_name):
        return set()
    return {column["name"] for column in inspector.get_columns(table_name, schema=SCHEMA)}


def _parent_question_fk_name(inspector: Inspector) -> str | None:
    if not _table_exists(inspector, QUESTION_NODE_TABLE):
        return None

    for foreign_key in inspector.get_foreign_keys(QUESTION_NODE_TABLE, schema=SCHEMA):
        if (
            foreign_key.get("constrained_columns") == ["parent_question_id"]
            and foreign_key.get("referred_table") == QUESTION_NODE_TABLE
            and foreign_key.get("referred_schema") == SCHEMA
            and foreign_key.get("referred_columns") == ["id"]
        ):
            return foreign_key.get("name")

    return None


def _create_parent_question_fk() -> None:
    op.create_foreign_key(
        QUESTION_NODE_PARENT_FK,
        QUESTION_NODE_TABLE,
        QUESTION_NODE_TABLE,
        ["parent_question_id"],
        ["id"],
        source_schema=SCHEMA,
        referent_schema=SCHEMA,
    )


def _normalize_parent_question_fk(inspector: Inspector) -> None:
    parent_fk_name = _parent_question_fk_name(inspector)
    if parent_fk_name is None:
        _create_parent_question_fk()
    elif parent_fk_name != QUESTION_NODE_PARENT_FK:
        op.drop_constraint(
            parent_fk_name,
            QUESTION_NODE_TABLE,
            schema=SCHEMA,
            type_="foreignkey",
        )
        _create_parent_question_fk()


def _index_exists(inspector: Inspector, table_name: str, index_name: str) -> bool:
    if not _table_exists(inspector, table_name):
        return False
    return any(index["name"] == index_name for index in inspector.get_indexes(table_name, schema=SCHEMA))


def upgrade() -> None:
    inspector = _inspector()
    question_node_columns = _column_names(inspector, QUESTION_NODE_TABLE)

    if "analysis_level" not in question_node_columns:
        op.add_column(
            QUESTION_NODE_TABLE,
            sa.Column("analysis_level", sa.String(length=64), nullable=False, server_default="question"),
            schema=SCHEMA,
        )
    if "parent_question_id" not in question_node_columns:
        op.add_column(
            QUESTION_NODE_TABLE,
            sa.Column("parent_question_id", postgresql.UUID(as_uuid=False), nullable=True),
            schema=SCHEMA,
        )
    if "comparable_group" not in question_node_columns:
        op.add_column(
            QUESTION_NODE_TABLE,
            sa.Column("comparable_group", sa.String(length=128), nullable=True),
            schema=SCHEMA,
        )
    if "business_domain" not in question_node_columns:
        op.add_column(
            QUESTION_NODE_TABLE,
            sa.Column("business_domain", sa.String(length=128), nullable=True),
            schema=SCHEMA,
        )
    if "survey_path_json" not in question_node_columns:
        op.add_column(
            QUESTION_NODE_TABLE,
            sa.Column(
                "survey_path_json",
                postgresql.JSONB(astext_type=sa.Text()),
                nullable=False,
                server_default=sa.text("'[]'::jsonb"),
            ),
            schema=SCHEMA,
        )

    inspector = _inspector()
    _normalize_parent_question_fk(inspector)

    inspector = _inspector()
    if not _table_exists(inspector, SURVEY_QUESTION_LINK_TABLE):
        op.create_table(
            SURVEY_QUESTION_LINK_TABLE,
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
            schema=SCHEMA,
        )

    inspector = _inspector()
    if not _index_exists(inspector, SURVEY_QUESTION_LINK_TABLE, SURVEY_QUESTION_LINK_TARGET_INDEX):
        op.create_index(
            SURVEY_QUESTION_LINK_TARGET_INDEX,
            SURVEY_QUESTION_LINK_TABLE,
            ["target_question_id"],
            schema=SCHEMA,
        )


def downgrade() -> None:
    inspector = _inspector()

    if _index_exists(inspector, SURVEY_QUESTION_LINK_TABLE, SURVEY_QUESTION_LINK_TARGET_INDEX):
        op.drop_index(
            SURVEY_QUESTION_LINK_TARGET_INDEX,
            table_name=SURVEY_QUESTION_LINK_TABLE,
            schema=SCHEMA,
        )

    inspector = _inspector()
    if _table_exists(inspector, SURVEY_QUESTION_LINK_TABLE):
        op.drop_table(SURVEY_QUESTION_LINK_TABLE, schema=SCHEMA)

    inspector = _inspector()
    parent_fk_name = _parent_question_fk_name(inspector)
    if parent_fk_name is not None:
        op.drop_constraint(
            parent_fk_name,
            QUESTION_NODE_TABLE,
            schema=SCHEMA,
            type_="foreignkey",
        )

    inspector = _inspector()
    question_node_columns = _column_names(inspector, QUESTION_NODE_TABLE)
    for column_name in [
        "survey_path_json",
        "business_domain",
        "comparable_group",
        "parent_question_id",
        "analysis_level",
    ]:
        if column_name in question_node_columns:
            op.drop_column(QUESTION_NODE_TABLE, column_name, schema=SCHEMA)
