"""RailOpt AI - Alembic Migration Environment
Loads configuration and SQLAlchemy metadata for schema migrations.
"""
from logging.config import fileConfig
import os
import json
from pathlib import Path
import sys

from sqlalchemy import engine_from_config
from sqlalchemy import pool, inspect

from alembic import context

# Ensure backend root is on sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.config import settings
from app.database.db import Base
# Import all models to register with Base.metadata
import app.database.models  # noqa: F401

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def get_url():
    return settings.DATABASE_URL


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode without an active DB engine."""
    url = get_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode with an active database connection."""
    configuration = config.get_section(config.config_ini_section, {})
    configuration["sqlalchemy.url"] = get_url()

    connectable = engine_from_config(
        configuration,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection, transactional_ddl=True,
            target_metadata=target_metadata,
        )

        if connection.dialect.name != "sqlite":
            raise RuntimeError("Only SQLite migration has been verified")
        migration = context.get_context()
        baseline, predecessor, head = "f91a4b61dde1", "p2_001", "p3_001"
        # Explicit BEGIN makes SQLite DDL and the version change atomic.
        connection.exec_driver_sql("BEGIN IMMEDIATE")
        schema = inspect(connection)
        tables = set(schema.get_table_names())
        if not tables and not schema.get_view_names():
            path = Path(__file__).with_name("baseline_f91a4b61dde1.json")
            for statement in json.loads(path.read_text(encoding="utf8")):
                connection.exec_driver_sql(statement)
            migration.stamp(context.script, baseline)
        version = migration.get_current_revision()
        if version not in (baseline, predecessor, head):
            raise RuntimeError("Unknown SQLite revision. Review on a backup first.")
        if version != head:
            for table in target_metadata.sorted_tables:
                if table.name in {"twin_heads", "twin_events"}:
                    continue
                if version == baseline and table.name in {"scenario_records", "scenario_items"}:
                    continue
                if not schema.has_table(table.name) or set(table.c.keys()) - {
                    col["name"] for col in schema.get_columns(table.name)
                }:
                    raise RuntimeError(f"Incomplete predecessor schema for {table.name}")
        with context.begin_transaction():
            context.run_migrations()
        schema = inspect(connection)
        installed = migration.get_current_revision()
        for table in target_metadata.sorted_tables:
            if installed == predecessor and table.name in {"twin_heads", "twin_events"}:
                continue
            if not schema.has_table(table.name):
                raise RuntimeError(f"Missing required table {table.name}")
            columns = {column["name"] for column in schema.get_columns(table.name)}
            if set(table.c.keys()) - columns:
                raise RuntimeError(f"Incomplete schema for {table.name}")
        connection.commit()


run_migrations_offline() if context.is_offline_mode() else run_migrations_online()
