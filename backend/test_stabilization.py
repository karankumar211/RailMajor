"""Phase 1 regression tests. All SQLite connections target disposable files."""
import hashlib
import os
from pathlib import Path
import secrets
import sqlite3
import subprocess
import sys

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import create_engine, inspect

from app.config import Settings, settings
from app.database.db import Base, SessionLocal
from app.database.models import User
from app.main import app

ROOT = Path(__file__).resolve().parent


def upgrade(path):
    return subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"], cwd=ROOT,
        env=dict(os.environ, DATABASE_URL="sqlite:///" + path.as_posix()),
        capture_output=True, text=True, timeout=60,
    )


def test_migration(tmp_path):
    path = tmp_path / "fresh.sqlite"
    for _ in range(2):
        result = upgrade(path)
        assert result.returncode == 0, result.stderr
    engine = create_engine("sqlite:///" + path.as_posix())
    inspector = inspect(engine)
    assert set(inspector.get_table_names()) == set(Base.metadata.tables) | {"alembic_version"}
    for table in Base.metadata.sorted_tables:
        assert {c["name"] for c in inspector.get_columns(table.name)} == set(table.c.keys())
        actual = {(f["constrained_columns"][0], f["referred_table"], f["referred_columns"][0])
                  for f in inspector.get_foreign_keys(table.name)}
        assert actual == {(f.parent.name, f.column.table.name, f.column.name) for f in table.foreign_keys}
    engine.dispose()
    with sqlite3.connect(path) as conn:
        assert conn.execute("SELECT version_num FROM alembic_version").fetchall() == [("p3_001",)]
        assert not conn.execute("PRAGMA foreign_key_check").fetchall()


def test_unknown_database_fails_closed(tmp_path):
    path = tmp_path / "unversioned.sqlite"
    with sqlite3.connect(path) as conn:
        conn.execute("CREATE TABLE preserved(value INTEGER)")
        conn.execute("INSERT INTO preserved VALUES (17)")
    assert upgrade(path).returncode != 0
    with sqlite3.connect(path) as conn:
        assert conn.execute("SELECT value FROM preserved").fetchall() == [(17,)]


def test_original_database_untouched(db, tmp_path):
    def snapshot():
        return {p.name: hashlib.sha256(p.read_bytes()).digest() for p in ROOT.glob("railopt.db*")}
    before = snapshot()
    assert Path(db.get_bind().url.database).parent == tmp_path
    assert db.connection().exec_driver_sql("PRAGMA foreign_keys").scalar() == 1
    db.add(User(user_id="probe", username="probe", hashed_password="unusable"))
    db.commit()
    assert db.query(User).count() == 1
    assert snapshot() == before


def test_memory_url_preserved():
    subprocess.run([sys.executable, "-c",
                    "from app.database.db import engine; "
                    "assert engine.url.database == ':memory:'; "
                    "assert engine.connect().exec_driver_sql('pragma database_list').first()[2] == ''"],
                   cwd=ROOT, env=dict(os.environ, DATABASE_URL="sqlite:///:memory:"), check=True)


def test_anonymous_writes_denied():
    with TestClient(app) as client:
        assert client.post("/api/v1/scenarios", json={}).status_code == 401
        assert client.post("/api/v1/recommendations/x/decision", json={
            "decision_type": "ACCEPT", "controller_id": "spoof"
        }).status_code == 401


def test_role_required(controller_headers, db):
    db.query(User).one().role = "viewer"
    db.commit()
    with TestClient(app) as client:
        assert client.post("/api/v1/recommendations/x/decision", headers=controller_headers,
                           json={"decision_type": "ACCEPT"}).status_code == 403


def test_production_config(monkeypatch):
    with pytest.raises(ValidationError):
        Settings(_env_file=None, ENVIRONMENT="production", JWT_SECRET="")
    with pytest.raises(ValidationError):
        Settings(_env_file=None, ENVIRONMENT="production", ENABLE_DEMO=True)
    monkeypatch.setattr(settings, "ENVIRONMENT", "production")
    with TestClient(app) as client:
        response = client.post("/api/v1/auth/register", json={
            "username": "guest", "password": secrets.token_urlsafe(), "role": "admin"})
        assert response.status_code == 403


def test_development_demo_opt_in(db, monkeypatch):
    from pydantic import SecretStr
    with TestClient(app):
        assert db.query(User).count() == 0
    password = secrets.token_urlsafe(24)
    monkeypatch.setattr(settings, "ENVIRONMENT", "development")
    monkeypatch.setattr(settings, "ENABLE_DEMO", True)
    monkeypatch.setattr(settings, "DEMO_PASSWORD", SecretStr(password))
    with TestClient(app) as client:
        body = {"username": "controller", "password": password}
        assert client.post("/api/v1/auth/login", json=body).status_code == 200
        monkeypatch.setattr(settings, "ENABLE_DEMO", False)
        assert client.post("/api/v1/auth/login", json=body).status_code == 401


def test_testing_cannot_select_application_database():
    with pytest.raises(ValidationError):
        Settings(_env_file=None, ENVIRONMENT="testing", DATABASE_URL="sqlite:///./railopt.db")


def test_registration_cannot_grant_admin():
    with TestClient(app) as client:
        response = client.post("/api/v1/auth/register", json={
            "username": "new_operator", "password": secrets.token_urlsafe(), "role": "admin"})
        assert response.status_code == 201
        assert response.json()["user"]["role"] == "controller"
