"""Select a unique SQLite file before any application import, even for script entry points."""
import os
import subprocess
import shutil
from pathlib import Path
import secrets
import sys
from tempfile import TemporaryDirectory

import pytest

if "app.database.db" in sys.modules or "app.config" in sys.modules:
    raise RuntimeError("Start tests in a fresh interpreter for database isolation")

_workspace = TemporaryDirectory(prefix="railopt-tests-")
_test_db = Path(_workspace.name) / "session.sqlite"
os.environ.update(DATABASE_URL="sqlite:///" + _test_db.as_posix(), ENVIRONMENT="testing",
                  ENABLE_DEMO="false", JWT_SECRET=secrets.token_urlsafe(48))

from app.database.db import Base, SessionLocal, engine
from legacy_fixture import prepare_legacy_fixture
from app.main import app
from fastapi.testclient import TestClient


@pytest.fixture(scope="session", autouse=True)
def isolated_backend():
    assert Path(engine.url.database).resolve() == _test_db.resolve()
    subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"],
                   cwd=Path(__file__).parent, check=True)
    shutil.copyfile(_test_db, _test_db.with_suffix(".empty"))
    prepare_legacy_fixture()
    engine.dispose()
    yield
    engine.dispose()
    _workspace.cleanup()


@pytest.fixture(autouse=True)
def dataset(request, isolated_backend, tmp_path):
    # Rebind the shared engine to a pristine file without deleting any records.
    from sqlalchemy import create_engine, event
    import app.database.db as storage
    from shutil import copyfile
    from pytest import MonkeyPatch
    with MonkeyPatch.context() as patch:
        local = create_engine("sqlite:///" + (tmp_path / "case.db").as_posix(),
                              connect_args={"check_same_thread": False})
        event.listen(local, "connect", storage.set_sqlite_pragma)
        patch.setattr(storage, "engine", local)
        SessionLocal.configure(bind=local)
        try:
            if request.module.__name__.split(".")[-1] in {"test_api", "test_optimizer", "test_simulation", "test_conflicts", "test_crud"}:
                copyfile(_test_db, tmp_path / "case.db")
            else:
                copyfile(_test_db.with_suffix(".empty"), tmp_path / "case.db")
            yield
        finally:
            SessionLocal.configure(bind=engine)
            local.dispose()


@pytest.fixture
def db(dataset):
    with SessionLocal() as session:
        yield session


@pytest.fixture
def controller_headers(dataset):
    credentials = {"username": "audit_dispatcher", "password": secrets.token_urlsafe(20)}
    with TestClient(app) as client:
        assert client.post("/api/v1/auth/register", json=credentials).status_code == 201
        response = client.post("/api/v1/auth/login", json=credentials)
        assert response.status_code == 200
        return {"Authorization": "Bearer " + response.json()["access_token"]}
