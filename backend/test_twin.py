import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import event as sql_event
from sqlalchemy.orm import Session
from starlette.websockets import WebSocketDisconnect

from app.config import settings
from app.data.synthetic_generator import Configuration, generate_scenario
from app.database.models import TwinHead, TwinEvent, User
from app.database.scenarios import store
from app.domain.disruptions import Disruption
from app.domain.events import Event, TransitionError
from app.main import app
from app.services.twin import repository as repo
from app.services.twin.reducer import reduce_event, replay
from experiments.digital_twin_stress import sequence, semantic_axes


def scenario(family="opposing", seed=42):
    return generate_scenario(Configuration(family=family, seed=seed))


def ev(version=0, time=0, kind="initialize", key="a", name=None, train=None, resource=None,
       source="synthetic"):
    return Event(scenario_id=key, event_id=name or f"e{version}", expected_version=version,
                 time=time, kind=kind, source=source,
                 payload={"train_id": train, "resource_id": resource} if train else None)


def step(s, state, kind, resource, time=0, idx=0, source="synthetic"):
    return reduce_event(s, state, ev(state.state_version, time, kind, train=s.trains[idx].id,
                                    resource=resource, source=source))


def test_clock_bounds_and_equal_time():
    s = scenario()
    first = reduce_event(s, None, ev())
    assert (first.simulation_time, first.state_version) == (0, 1)
    with pytest.raises(ValidationError):
        ev(1, -1, "advance")
    after = replay(s, [ev(1, 10, "advance"), ev(2, 10, "advance")], first)
    assert after.state_version == 3 and after.positions == first.positions
    for t in (9, s.config.horizon+1):
        with pytest.raises(TransitionError, match="INVALID_TIME"):
            reduce_event(s, after, ev(3, t, "advance"))
    end = reduce_event(s, after, ev(3, s.config.horizon, "advance"))
    with pytest.raises(TransitionError, match="HORIZON"):
        step(s, end, "release", s.trains[0].initial_position, s.config.horizon)


def test_atomic_lifecycle_and_measurement():
    s = scenario()
    t = s.trains[0]
    a, b = t.stops
    block = s.arcs[0].block
    state = reduce_event(s, None, ev())
    old_digest = state.snapshot_fingerprint
    assert not any(r.occupants for r in state.resources)
    assert state.positions[0].times[0].actual_arrival is None
    with pytest.raises(ValidationError):
        state.positions[0].delay = 8
    waiting = step(s, state, "release", a.platform)
    held = step(s, waiting, "hold_start", a.platform)
    with pytest.raises(TransitionError, match="HOLD_ACTIVE"):
        step(s, held, "depart", a.platform)
    ready = step(s, held, "hold_end", a.platform, 9)
    running = step(s, ready, "depart", a.platform, 10)
    assert running.positions[0].resource_id == block
    assert running.positions[0].times[0].actual_departure == 10
    assert running.positions[0].times[1].predicted_arrival == b.arrival+10
    assert running.positions[0].times[1].actual_arrival is None
    assert running.positions[0].delay_basis == "MEASURED"
    arrival = step(s, running, "arrive", b.platform, b.arrival+30)
    assert arrival.positions[0].times[1].actual_arrival == b.arrival+30
    assert arrival.positions[0].delay == 30
    assert arrival.positions[0].stop_index == 1
    resources = {r.resource_id: r for r in arrival.resources}
    assert resources[block].count == 0 and resources[b.platform].count == 1
    assert resources[block].last_release.entered == 10
    assert resources[block].last_release.released == b.arrival+30
    done = step(s, arrival, "complete", b.platform, b.departure+30)
    assert done.positions[0].lifecycle == "COMPLETED"
    assert not any(r.occupants for r in done.resources)
    with pytest.raises(TransitionError):
        step(s, done, "enter", block, b.departure+30)
    assert state.snapshot_fingerprint == old_digest
    assert waiting.positions[0].resource_id == a.platform


@pytest.mark.parametrize("kind", ["depart", "arrive", "enter", "exit", "hold_end", "complete"])
def test_not_released(kind):
    s = scenario()
    with pytest.raises(TransitionError):
        step(s, reduce_event(s, None, ev()), kind, s.arcs[0].block)


def test_intermediate_cannot_skip():
    s = scenario("normal")
    t = s.trains[0]
    start = reduce_event(s, None, ev())
    ready = step(s, start, "release", t.initial_position, t.release)
    with pytest.raises(TransitionError, match="WRONG_RESOURCE"):
        step(s, ready, "enter", s.arcs[2].block, t.release)
    running = step(s, ready, "enter", s.arcs[0].block, t.release)
    with pytest.raises(TransitionError, match="WRONG_RESOURCE"):
        step(s, running, "exit", s.arcs[1].block, t.stops[1].arrival)
    at = step(s, running, "exit", s.arcs[0].block, t.stops[1].arrival)
    assert at.positions[0].next_resource == s.arcs[2].block
    with pytest.raises(TransitionError):
        step(s, at, "complete", t.stops[1].platform, t.stops[1].departure)
    again = step(s, at, "depart", t.stops[1].platform, t.stops[1].departure)
    assert again.positions[0].resource_id == s.arcs[2].block != s.arcs[3].block


def test_capacity_observation_and_atomic_rejection():
    s = scenario()
    st = reduce_event(s, None, ev())
    for i in (0, 1):
        st = step(s, st, "release", s.trains[i].initial_position, idx=i)
    block = s.arcs[0].block
    st = step(s, st, "enter", block)
    with pytest.raises(TransitionError, match="NO_CAPACITY"):
        step(s, st, "enter", block, idx=1)
    assert st.positions[1].resource_id == s.trains[1].initial_position
    observed = step(s, st, "enter", block, idx=1, source="observation")
    assert observed.diagnostics[0].code == "OVER_CAPACITY"
    assert len(observed.diagnostics[0].train_ids) == 2
    assert next(r for r in observed.resources if r.resource_id == block).count == 2


def test_disruptions_and_no_eviction():
    s = scenario()
    block = s.arcs[0].block
    ds = tuple(Disruption(id=f"X{i}", start=5, end=15, target=block, kind=kind, **params)
               for i, (kind, params) in enumerate([
                   ("weather", {"runtime_percent": 125}), ("weather", {"runtime_percent": 110}),
                   ("speed_limit", {"speed_kmh": 40}), ("speed_limit", {"speed_kmh": 20}),
                   ("capacity_reduction", {"capacity": 0}), ("maintenance", {}), ("track_closure", {})]))
    s = s.model_copy(update={"disruptions": ds})
    st = reduce_event(s, None, ev())
    st = step(s, st, "release", s.trains[0].initial_position)
    st = step(s, st, "enter", block, 4)
    active = reduce_event(s, st, ev(3, 5, "advance"))
    r = next(r for r in active.resources if r.resource_id == block)
    assert r.occupied_restricted and r.count == 1 and not r.available
    assert (r.effective_capacity, r.speed_kmh, r.runtime_percent) == (0, 20, 125)
    clear = reduce_event(s, active, ev(4, 15, "advance"))
    assert not clear.active_disruptions and clear.positions == st.positions
    assert not clear.diagnostics


def test_compound_delay_and_platform_reopening():
    s = scenario("compound")
    t = s.trains[0]
    ready = t.release + t.initial_delay
    st = reduce_event(s, None, ev())
    assert st.positions[0].delay == t.initial_delay
    with pytest.raises(TransitionError, match="BEFORE_RELEASE"):
        step(s, st, "release", t.initial_position, ready-1)
    st = step(s, st, "release", t.initial_position, ready)
    st = step(s, st, "enter", s.arcs[0].block, ready)
    with pytest.raises(TransitionError, match="NO_CAPACITY"):
        step(s, st, "exit", s.arcs[0].block, 3599)
    assert step(s, st, "exit", s.arcs[0].block, 3600).positions[0].lifecycle == "DWELLING"


def test_independent_process_replay():
    code = """
from app.data.synthetic_generator import Configuration, generate_scenario
from app.services.twin.reducer import replay
from experiments.digital_twin_stress import sequence
s = generate_scenario(Configuration(family='opposing'))
print(replay(s, sequence(s, 'b')).snapshot_fingerprint)
"""
    s = scenario()
    expected = replay(s, sequence(s, "a")).snapshot_fingerprint
    for seed in ("1", "777"):
        assert subprocess.check_output([sys.executable, "-c", code], text=True,
                                       env=dict(os.environ, PYTHONHASHSEED=seed)).strip() == expected


@pytest.mark.parametrize("family", ["normal", "single", "compound", "maintenance", "opposing", "congestion"])
def test_operational_diversity(family):
    assert semantic_axes(scenario(family, 7)) != semantic_axes(scenario(family, 12))


def test_history_retry_and_branch(db):
    s = scenario()
    store(db, s, "a")
    events = list(sequence(s, "a"))
    accepted = [repo.accept(db, "a", e).state for e in events]
    for i, state in enumerate(accepted, 1):
        assert repo.historical(db, "a", i) == state
    assert repo.current(db, "a") == accepted[-1]
    receipt = repo.accept(db, "a", events[2])
    assert receipt.duplicate and receipt.state == accepted[2]
    with pytest.raises(TransitionError, match="EVENT_ID_CONFLICT"):
        repo.accept(db, "a", events[2].model_copy(update={"time": 7}))
    branch = replay(s, [ev(1, 100, "advance")], accepted[0])
    assert branch.simulation_time == 100 and repo.current(db, "a") == accepted[-1]
    assert len(repo.journal(db, "a", 100)) == len(events)


def test_sql_rollback(db):
    store(db, scenario(), "a")
    repo.accept(db, "a", ev())
    def fail(*args):
        raise RuntimeError("injected event insert failure")
    sql_event.listen(TwinEvent, "before_insert", fail)
    try:
        with pytest.raises(RuntimeError, match="injected"):
            repo.accept(db, "a", ev(1, 10, "advance"))
    finally:
        sql_event.remove(TwinEvent, "before_insert", fail)
    assert repo.current(db, "a").state_version == 1 and db.query(TwinEvent).count() == 1


@pytest.mark.parametrize("same", [False, True])
def test_concurrent_sessions(db, same):
    engine = db.get_bind()
    store(db, scenario(), "a")
    repo.accept(db, "a", ev())
    barrier = Barrier(2)
    def worker(i):
        with Session(engine) as other:
            barrier.wait(timeout=10)
            try:
                result = repo.accept(other, "a", ev(1, 10, "advance", name="same" if same else str(i)))
                return "duplicate" if result.duplicate else "accepted"
            except TransitionError as exc:
                return exc.code
    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(worker, range(2)))
    assert sorted(results) == sorted(["accepted", "duplicate" if same else "STALE_VERSION"])
    assert db.query(TwinEvent).count() == 2 and repo.current(db, "a").state_version == 2


def test_api_and_notifications(db, controller_headers):
    for key in ("a", "b"):
        store(db, scenario(), key)
    a = "/api/v1/scenarios/a/twin"
    b = a.replace("/a/", "/b/")
    with TestClient(app) as client:
        assert client.get(a+"/state").status_code == 401
        with pytest.raises(WebSocketDisconnect):
            with client.websocket_connect(a+"/ws"):
                pass
        client.headers.update(controller_headers)
        assert client.get(a+"/state").status_code == 409
        assert client.get(a.replace("/a/", "/unknown/")+"/state").status_code == 404
        with client.websocket_connect(a+"/ws", headers=controller_headers) as ws:
            assert ws.receive_json()["subscribed"] == "a"
            assert client.post(b+"/initialize", json=ev(key="b").model_dump()).status_code == 200
            init = client.post(a+"/initialize", json=ev().model_dump()).json()
            assert ws.receive_json()["scenario_id"] == "a"
            assert client.post(a+"/initialize", json=ev().model_dump()).json()["duplicate"]
            assert client.post(a+"/initialize", json=ev(name="other").model_dump()).status_code == 409
            assert client.post(a+"/events", json=ev(1, 5, "advance", key="b").model_dump()).status_code == 422
            assert client.post(a+"/advance", json=ev(0, 1, "advance", name="stale").model_dump()).status_code == 409
            advanced = client.post(a+"/advance", json=ev(1, 6, "advance").model_dump()).json()["state"]
            notice = ws.receive_json()
            assert notice["state_version"] == 2 and notice["simulation_time"] == 6
            assert notice["snapshot_fingerprint"] == advanced["snapshot_fingerprint"]
            assert repo.current(db, "a").simulation_time == 6
        assert client.get(b+"/state").json()["simulation_time"] == 0
        assert client.get(a+"/state/1").json() == init["state"]
        for suffix in ("state", "trains", "resources", "events", "disruptions"):
            assert client.get(a+"/"+suffix).status_code == 200
        assert client.get(a+"/state").json() == advanced
        assert db.query(TwinEvent).count() == 3
        db.query(User).one().role = "viewer"
        db.commit()
        assert client.get(a+"/state").status_code == 403


@pytest.mark.parametrize("train,resource,code", [
    ("absent", "NDLS_PF_1", "UNKNOWN_TRAIN"), ("TR_12423", "absent", "UNKNOWN_RESOURCE")])
def test_invalid_reference(train, resource, code):
    s = scenario()
    with pytest.raises(TransitionError, match=code):
        replay(s, [ev(), ev(1, 0, "release", train=train, resource=resource)])


def test_new_metadata_offset_and_legacy_naive(db):
    from datetime import UTC, datetime
    db.add_all([User(user_id="old", username="old", hashed_password="unused",
                     created_at=datetime(2000, 1, 1)),
                User(user_id="new", username="new", hashed_password="unused")])
    db.commit()
    assert db.get(User, "old").created_at.tzinfo is None
    assert db.get(User, "new").created_at.tzinfo == UTC


def test_phase_two_startup_guard(tmp_path, monkeypatch):
    from pathlib import Path
    from sqlalchemy import create_engine
    from app.database import db as storage
    path = tmp_path / "upgrade.sqlite"
    url = "sqlite:///" + path.as_posix()
    args = [sys.executable, "-m", "alembic", "upgrade"]
    options = dict(cwd=Path(__file__).parent, env=dict(os.environ, DATABASE_URL=url), check=True)
    subprocess.run(args + ["p2_001"], **options)
    engine = create_engine(url)
    monkeypatch.setattr(storage, "engine", engine)
    before = path.read_bytes()
    with pytest.raises(RuntimeError, match="Migration required"):
        with TestClient(app):
            pass
    assert path.read_bytes() == before
    with Session(engine) as session:
        store(session, scenario(), "pre")
    engine.dispose()
    subprocess.run(args + ["head"], **options)
    with TestClient(app):
        storage.check_revision()
    with Session(engine) as session:
        assert repo.scenario_for(session, "pre") == scenario()
    engine.dispose()


def test_double_track_and_active_platform_restriction():
    s = scenario("normal")
    a = s.arcs[0]
    st = reduce_event(s, None, ev())
    t = s.trains[0]
    st = step(s, st, "release", t.initial_position, t.release)
    st = step(s, st, "enter", a.block, t.release)
    by_id = {r.resource_id: r for r in st.resources}
    assert by_id[a.block].count == 1 and by_id[s.arcs[1].block].available
    with pytest.raises(TransitionError, match="ZERO_BLOCK_DURATION"):
        step(s, st, "exit", a.block, t.release)
    c = scenario("compound")
    restricted = replay(c, [ev(), ev(1, 900, "advance")])
    assert next(r for r in restricted.resources if r.resource_id == "TDL_PF_1").effective_capacity == 0


def test_production_ingestion_disabled(controller_headers, db, monkeypatch):
    store(db, scenario(), "a")
    monkeypatch.setattr(settings, "ENVIRONMENT", "production")
    with TestClient(app, headers=controller_headers) as client:
        response = client.post("/api/v1/scenarios/a/twin/initialize", json=ev().model_dump())
        assert response.status_code == 403
    assert db.query(TwinHead).count() == 0
