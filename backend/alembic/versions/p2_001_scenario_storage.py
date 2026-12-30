"""Add immutable scenario inputs without changing historical keys or tables."""
from alembic import op
import sqlalchemy as sa

revision = "p2_001"
down_revision = "f91a4b61dde1"


def upgrade():
    records = op.create_table(
        "scenario_records",
        sa.Column("scenario_id", sa.String(100), primary_key=True),
        sa.Column("fingerprint", sa.String(64)),
        sa.Column("canonical_json", sa.Text()),
        sa.Column("legacy", sa.Boolean(), nullable=False),
    )
    op.create_table(
        "scenario_items",
        sa.Column("scenario_id", sa.String(100), sa.ForeignKey("scenario_records.scenario_id"), primary_key=True),
        sa.Column("category", sa.String(32), primary_key=True),
        sa.Column("item_id", sa.String(100), primary_key=True),
        sa.Column("payload", sa.JSON(), nullable=False),
    )
    op.bulk_insert(records, [{"scenario_id": "legacy", "legacy": True}])


def downgrade():
    raise RuntimeError("Downgrade would discard scenario records")
