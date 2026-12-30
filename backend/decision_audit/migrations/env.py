"""Independent extension to p3_001. Never default to the operator database."""
import os
from alembic import context
from sqlalchemy import create_engine, inspect
from decision_audit.ledger import events, check_schema

engine = context.config.attributes.get("engine")
if engine is None:
    engine = create_engine(os.environ["DATABASE_URL"])
if engine.dialect.name != "sqlite":
    raise RuntimeError("Only SQLite research copies supported")
with engine.connect() as connection:
    connection.exec_driver_sql("BEGIN IMMEDIATE")
    if connection.exec_driver_sql("SELECT version_num FROM alembic_version").scalars().all()!=["p3_001"]:
        raise RuntimeError("Expected core revision p3_001")
    if not {"users","scenario_records","twin_events","twin_heads"} <= set(inspect(connection).get_table_names()):
        raise RuntimeError("Incomplete core schema")
    context.configure(connection=connection, version_table="decision_revision",
                      target_metadata=events.metadata, transactional_ddl=True)
    context.run_migrations()
    check_schema(connection)
    connection.commit()
