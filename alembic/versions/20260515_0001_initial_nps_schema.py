"""initial nps schema

Revision ID: 20260515_0001
Revises:
Create Date: 2026-05-15
"""

from alembic import op

from nps_platform.db import Base
from nps_platform.models import ai, analytics, core, raw, semantic  # noqa: F401

revision = "20260515_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    for schema in ["raw", "core", "semantic", "ai", "analytics"]:
        op.execute(f"CREATE SCHEMA IF NOT EXISTS {schema}")
    Base.metadata.create_all(bind=op.get_bind())


def downgrade() -> None:
    Base.metadata.drop_all(bind=op.get_bind())
    for schema in ["analytics", "ai", "semantic", "core", "raw"]:
        op.execute(f"DROP SCHEMA IF EXISTS {schema} CASCADE")
