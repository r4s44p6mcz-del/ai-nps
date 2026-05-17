"""add llm raw output created_at

Revision ID: 20260516_0003
Revises: 20260516_0002
Create Date: 2026-05-16
"""

import sqlalchemy as sa
from sqlalchemy.engine.reflection import Inspector

from alembic import op

revision = "20260516_0003"
down_revision = "20260516_0002"
branch_labels = None
depends_on = None

SCHEMA = "ai"
TABLE = "llm_raw_output"


def _inspector() -> Inspector:
    return sa.inspect(op.get_bind())


def _column_names(inspector: Inspector) -> set[str]:
    if TABLE not in inspector.get_table_names(schema=SCHEMA):
        return set()
    return {column["name"] for column in inspector.get_columns(TABLE, schema=SCHEMA)}


def upgrade() -> None:
    if "created_at" not in _column_names(_inspector()):
        op.add_column(
            TABLE,
            sa.Column(
                "created_at",
                sa.DateTime(),
                nullable=False,
                server_default=sa.func.now(),
            ),
            schema=SCHEMA,
        )
        op.alter_column(TABLE, "created_at", server_default=None, schema=SCHEMA)


def downgrade() -> None:
    if "created_at" in _column_names(_inspector()):
        op.drop_column(TABLE, "created_at", schema=SCHEMA)
