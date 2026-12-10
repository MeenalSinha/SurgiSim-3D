"""Add system_events table for Phase 12/14 security and operational observability."""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0002_system_events"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "system_events",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("source", sa.String(length=32), nullable=False),
        sa.Column("severity", sa.String(length=16), nullable=False),
        sa.Column("event_type", sa.String(length=64), nullable=False),
        sa.Column("correlation_id", sa.String(length=64), nullable=False),
        sa.Column("actor_username", sa.String(length=64), nullable=True),
        sa.Column("details", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_system_events_correlation_id", "system_events", ["correlation_id"], unique=False)
    op.create_index("ix_system_events_source", "system_events", ["source"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_system_events_source", table_name="system_events")
    op.drop_index("ix_system_events_correlation_id", table_name="system_events")
    op.drop_table("system_events")
