"""RailOpt AI - Database Configuration & Session Management
Supports production PostgreSQL and SQLite fallback with WAL concurrency,
connection pooling, foreign key enforcement, and health probes.
"""
import logging
from typing import Generator
from sqlalchemy.pool import StaticPool
from sqlalchemy.engine import make_url
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import declarative_base, sessionmaker, Session
from app.config import settings

logger = logging.getLogger("railopt.database")

DATABASE_URL = settings.DATABASE_URL


# Explicit URLs (including SQLite memory and relative URLs) retain SQLAlchemy semantics.
# Configure engine options based on dialect
if DATABASE_URL.startswith("sqlite"):
    engine = create_engine(
        DATABASE_URL,
        **({"poolclass": StaticPool} if make_url(DATABASE_URL).database in (None, "", ":memory:") else {}),
        connect_args={"check_same_thread": False, "timeout": 15},
        echo=False,
        pool_pre_ping=True,
    )

    @event.listens_for(engine, "connect")
    def set_sqlite_pragma(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA synchronous=NORMAL")
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA busy_timeout=10000")
        cursor.close()

else:
    # PostgreSQL Configuration
    engine = create_engine(
        DATABASE_URL,
        pool_size=10,
        max_overflow=20,
        pool_timeout=30,
        pool_recycle=300,
        pool_pre_ping=True,
        echo=False,
    )

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a managed database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_db_connection() -> dict:
    """Probes the configured database and returns its operational status."""
    dialect = engine.dialect.name
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return {
            "status": "connected",
            "dialect": dialect,
            "url": dialect,
        }
    except Exception:
        logger.warning("Database connection probe failed")
        return {
            "status": "unhealthy",
            "dialect": dialect,
            "url": dialect,
        }


def check_revision():
    """Never run DDL at startup, including on a missing SQLite file."""
    from pathlib import Path
    from sqlalchemy import inspect
    message = "Migration required. Back up the database and run python -m alembic upgrade head."
    url = engine.url
    if engine.dialect.name == "sqlite" and url.database not in (None, "", ":memory:"):
        if not Path(url.database).is_file():
            raise RuntimeError(message)
        # Check the revision before the engine's SQLite WAL hook runs.
        import sqlite3
        from contextlib import closing
        uri = Path(url.database).resolve().as_uri() + "?mode=ro"
        with closing(sqlite3.connect(uri, uri=True)) as raw:
            try:
                revisions = raw.execute("SELECT version_num FROM alembic_version").fetchall()
            except sqlite3.OperationalError as exc:
                raise RuntimeError(message) from exc
            if revisions != [("p3_001",)]:
                raise RuntimeError(message)
    with engine.connect() as conn:
        tables = set(inspect(conn).get_table_names())
        if not {"alembic_version", "twin_heads", "twin_events", "scenario_records", "users"} <= tables:
            raise RuntimeError(message)
        if conn.execute(text("SELECT version_num FROM alembic_version")).scalars().all() != ["p3_001"]:
            raise RuntimeError(message)
