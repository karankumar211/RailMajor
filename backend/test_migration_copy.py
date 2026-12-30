"""Use a byte-copy of the local DB when available, otherwise build an empty frozen predecessor."""
from contextlib import closing
from hashlib import sha256
import json
import shutil
import sqlite3

from test_stabilization import ROOT, upgrade
from app.database.models import Base
from app.database.scenarios import store
from app.data.synthetic_generator import generate_scenario, Configuration
from sqlalchemy import create_engine
from sqlalchemy.orm import Session


def original():
    return {p.name: sha256(p.read_bytes()).digest() for p in ROOT.glob("railopt.db*")}


def schema(conn, table):
    columns = tuple(sorted((row[1], row[5]) for row in conn.execute(f'PRAGMA table_info("{table}")')))
    keys = tuple(sorted(row[2:5] for row in conn.execute(f'PRAGMA foreign_key_list("{table}")')))
    return columns, keys


def history(path):
    with closing(sqlite3.connect(path)) as conn:
        assert conn.execute("PRAGMA integrity_check").fetchone() == ("ok",)
        assert not conn.execute("PRAGMA foreign_key_check").fetchall()
        tables = conn.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
        result = {}
        for (table,) in tables:
            if table in {"alembic_version", "scenario_records", "scenario_items", "twin_heads", "twin_events"}:
                continue
            name = table.replace('"', '""')
            rows = conn.execute(f'SELECT * FROM "{name}" ORDER BY rowid').fetchall()
            result[table] = (schema(conn, name), len(rows), sha256(repr(rows).encode()).hexdigest())
        return result


def test_preserve_predecessor_and_converge(tmp_path):
    before = original()
    old = tmp_path / "predecessor.sqlite"
    fresh = tmp_path / "fresh.sqlite"
    if "railopt.db" in before:
        for name in before:
            shutil.copyfile(ROOT / name, str(old) + name[len("railopt.db"):])
    else:
        with closing(sqlite3.connect(old)) as conn:
            for statement in json.loads((ROOT / "alembic/baseline_f91a4b61dde1.json").read_text()):
                conn.execute(statement)
            conn.execute("CREATE TABLE alembic_version(version_num TEXT PRIMARY KEY)")
            conn.execute("INSERT INTO alembic_version VALUES ('f91a4b61dde1')")
            conn.commit()
    previous = history(old)
    print("Historical rows by table", {k: v[1] for k, v in previous.items()})
    for path in (fresh, old, old):
        result = upgrade(path)
        assert result.returncode == 0, result.stderr
    with closing(sqlite3.connect(old)) as migrated, closing(sqlite3.connect(fresh)) as clean:
        for table in Base.metadata.tables:
            assert schema(migrated, table) == schema(clean, table), table
        assert migrated.execute("SELECT version_num FROM alembic_version").fetchall() == [("p3_001",)]
        assert migrated.execute("SELECT scenario_id FROM scenario_records WHERE legacy=1").fetchall() == [("legacy",)]
    assert previous == history(old)
    engine = create_engine("sqlite:///" + old.as_posix())
    with Session(engine) as db:
        store(db, generate_scenario(Configuration()))
    engine.dispose()
    assert previous == history(old)
    assert before == original()


def test_unknown_version_and_partial_stamp_rejected(tmp_path):
    for version in ("unknown", "p3_001", "p2_001", "f91a4b61dde1"):
        path = tmp_path / (version + ".sqlite")
        with closing(sqlite3.connect(path)) as conn:
            conn.execute("CREATE TABLE alembic_version(version_num TEXT PRIMARY KEY)")
            conn.execute("INSERT INTO alembic_version VALUES (?)", (version,))
            conn.commit()
        assert upgrade(path).returncode != 0
        with closing(sqlite3.connect(path)) as conn:
            assert conn.execute("SELECT version_num FROM alembic_version").fetchall() == [(version,)]
            assert conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall() == [("alembic_version",)]
