"""Append-only advisory decisions. Forward-only to protect retained evidence."""
from alembic import op
import sqlalchemy as sa

revision = "p15_001"
down_revision = None


def upgrade():
    op.create_table("decision_events",
        sa.Column("sequence", sa.Integer, primary_key=True),
        sa.Column("token", sa.String(64), unique=True, nullable=False),
        sa.Column("body", sa.Text, nullable=False),
        sa.Column("previous", sa.String(64), nullable=False),
        sa.Column("current", sa.String(64), unique=True, nullable=False))
    for verb in ("UPDATE", "DELETE"):
        op.execute(f"""CREATE TRIGGER audit_no_{verb} BEFORE {verb} ON decision_events
            BEGIN SELECT RAISE(ABORT,'immutable audit'); END""")
    # REPLACE can bypass delete triggers on SQLite. Fence every unique key.
    op.execute("""CREATE TRIGGER audit_next BEFORE INSERT ON decision_events
        WHEN NEW.sequence != COALESCE((SELECT MAX(sequence) FROM decision_events),0)+1
        OR NEW.previous != COALESCE((SELECT current FROM decision_events ORDER BY sequence DESC LIMIT 1),
        '0000000000000000000000000000000000000000000000000000000000000000')
        OR EXISTS (SELECT 1 FROM decision_events WHERE token=NEW.token OR current=NEW.current)
        BEGIN SELECT RAISE(ABORT,'invalid audit append'); END""")


def downgrade():
    raise RuntimeError("Audit evidence is retained. Restore a verified pre-upgrade copy separately.")

