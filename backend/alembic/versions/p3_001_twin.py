"""Add only the current materialization and ordered event journal."""
import sqlalchemy as sa
from alembic import op

revision = "p3_001"
down_revision = "p2_001"


def upgrade():
    op.create_table(
        "twin_heads",
        sa.Column("scenario_id", sa.String(100), sa.ForeignKey("scenario_records.scenario_id"), primary_key=True),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("snapshot", sa.Text(), nullable=False),
    )
    op.create_table(
        "twin_events",
        sa.Column("scenario_id", sa.String(100), sa.ForeignKey("twin_heads.scenario_id"), primary_key=True),
        sa.Column("event_id", sa.String(100), primary_key=True),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("digest", sa.String(64), nullable=False),
        sa.UniqueConstraint("scenario_id", "version"),
    )


def downgrade():
    raise RuntimeError("Downgrade would discard accepted twin history")
