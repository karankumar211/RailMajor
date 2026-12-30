"""One transaction per accepted event. No in-process locks."""
from dataclasses import dataclass
from sqlalchemy import select, update
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.orm import Session
from app.database.models import TwinHead, TwinEvent
from app.database.scenarios import load
from app.domain.events import Event, TransitionError
from app.domain.state import Snapshot
from .reducer import reduce_event


@dataclass(frozen=True)
class Receipt:
    state: Snapshot
    duplicate: bool


def scenario_for(db, key):
    try:
        return load(db, key).scenario
    except LookupError as exc:
        raise TransitionError("UNKNOWN_SCENARIO", 404) from exc


def current(db, key):
    raw = db.scalar(select(TwinHead.snapshot).where(TwinHead.scenario_id == key))
    if raw is None:
        scenario_for(db, key)
        raise TransitionError("UNINITIALIZED", 409)
    return Snapshot.model_validate_json(raw)


def journal(db, key, version):
    return db.scalars(select(TwinEvent).where(TwinEvent.scenario_id == key, TwinEvent.version <= version)
                      .order_by(TwinEvent.version)).all()


def historical(db, key, version):
    scenario = scenario_for(db, key)
    rows = journal(db, key, version)
    if not rows or len(rows) != version:
        current(db, key)
        raise TransitionError("UNKNOWN_VERSION", 404)
    state = None
    for row in rows:
        event = Event.model_validate_json(row.body)
        state = reduce_event(scenario, state, event)
        if (state.scenario_id != key or state.state_version != row.version or
                state.snapshot_fingerprint != row.digest):
            raise TransitionError("REPLAY_MISMATCH", 500)
    return state


def retry(db, event):
    row = db.get(TwinEvent, (event.scenario_id, event.event_id))
    if row:
        if Event.model_validate_json(row.body) != event:
            raise TransitionError("EVENT_ID_CONFLICT", 409)
        return Receipt(historical(db, event.scenario_id, row.version), True)


def accept(db: Session, key: str, event: Event) -> Receipt:
    if key != event.scenario_id:
        raise TransitionError("CROSS_SCENARIO")
    try:
        scenario = scenario_for(db, key)
        duplicate = retry(db, event)
        if duplicate:
            return duplicate
        if event.kind == "initialize":
            state = reduce_event(scenario, None, event)
            statement = insert(TwinHead).values(scenario_id=key, version=1,
                                                snapshot=state.model_dump_json()).on_conflict_do_nothing()
        else:
            previous = current(db, key)
            if previous.state_version != event.expected_version:
                duplicate = retry(db, event)
                if duplicate:
                    return duplicate
            state = reduce_event(scenario, previous, event)
            statement = update(TwinHead).where(
                TwinHead.scenario_id == key, TwinHead.version == event.expected_version
            ).values(version=state.state_version, snapshot=state.model_dump_json())
        if db.execute(statement).rowcount != 1:
            db.rollback()
            duplicate = retry(db, event)
            if duplicate:
                return duplicate
            code = "ALREADY_INITIALIZED" if event.kind == "initialize" else "STALE_VERSION"
            raise TransitionError(code, 409, current_version=current(db, key).state_version)
        db.add(TwinEvent(scenario_id=key, event_id=event.event_id, version=state.state_version,
                         body=event.model_dump_json(), digest=state.snapshot_fingerprint))
        db.commit()
        return Receipt(state, False)
    except Exception:
        db.rollback()
        raise
