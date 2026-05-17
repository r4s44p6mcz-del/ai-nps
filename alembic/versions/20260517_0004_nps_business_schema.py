"""add nps business schema

Revision ID: 20260517_0004
Revises: 20260516_0003
Create Date: 2026-05-17
"""

from alembic import op

from nps_platform.db import Base
from nps_platform.models import business  # noqa: F401

revision = "20260517_0004"
down_revision = "20260516_0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS nps_business")
    Base.metadata.create_all(bind=op.get_bind(), tables=_business_tables())


def downgrade() -> None:
    op.execute("DROP SCHEMA IF EXISTS nps_business CASCADE")


def _business_tables():
    return [
        table
        for table in Base.metadata.sorted_tables
        if table.schema == "nps_business"
    ]
