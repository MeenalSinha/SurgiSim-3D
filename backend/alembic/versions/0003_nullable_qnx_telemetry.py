"""Allow nullable QNX telemetry fields so missing telemetry is never disguised as zero/false defaults."""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0003_nullable_qnx_telemetry"
down_revision = "0002_system_events"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("qnx_decisions") as batch_op:
        batch_op.alter_column("policy_version", existing_type=sa.String(length=32), nullable=True)
        batch_op.alter_column("policy_sha256", existing_type=sa.String(length=64), nullable=True)
        batch_op.alter_column("processing_duration_ns", existing_type=sa.BigInteger(), nullable=True)
        batch_op.alter_column("deadline_met", existing_type=sa.Boolean(), nullable=True)


def downgrade() -> None:
    op.execute(sa.text("UPDATE qnx_decisions SET policy_version = 'unknown' WHERE policy_version IS NULL"))
    op.execute(sa.text("UPDATE qnx_decisions SET policy_sha256 = '' WHERE policy_sha256 IS NULL"))
    op.execute(sa.text("UPDATE qnx_decisions SET processing_duration_ns = 0 WHERE processing_duration_ns IS NULL"))
    op.execute(sa.text("UPDATE qnx_decisions SET deadline_met = false WHERE deadline_met IS NULL"))
    with op.batch_alter_table("qnx_decisions") as batch_op:
        batch_op.alter_column("deadline_met", existing_type=sa.Boolean(), nullable=False)
        batch_op.alter_column("processing_duration_ns", existing_type=sa.BigInteger(), nullable=False)
        batch_op.alter_column("policy_sha256", existing_type=sa.String(length=64), nullable=False)
        batch_op.alter_column("policy_version", existing_type=sa.String(length=32), nullable=False)
