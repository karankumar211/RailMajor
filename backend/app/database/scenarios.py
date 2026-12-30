"""Aggregate adapters. Only these tables participate in new scenario writes."""
from uuid import uuid4
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.domain.scenario import Scenario, Exchange
from .models import ScenarioItem, ScenarioRecord


class DuplicateScenario(ValueError):
    pass


def projections(scenario: Scenario):
    for t in scenario.trains:
        yield "trains", t.id, t.model_dump(mode="json")
        yield "timetables", t.id, [s.model_dump(mode="json") for s in t.stops]
        yield "movements", t.id, {"position": t.initial_position, "lifecycle": t.lifecycle, "time": 0}
    for d in scenario.disruptions:
        yield "disruptions", d.id, d.model_dump(mode="json")


def store(db: Session, scenario: Scenario, scenario_id: str | None = None) -> str:
    key = scenario_id or "SCEN_" + uuid4().hex
    if key in {"default", "legacy"}:
        raise DuplicateScenario("Reserved scenario identifier")
    try:
        db.add(ScenarioRecord(scenario_id=key, fingerprint=scenario.fingerprint,
                              canonical_json=scenario.canonical().decode(), legacy=False))
        db.flush()
        for category, item_id, payload in projections(scenario):
            db.add(ScenarioItem(scenario_id=key, category=category, item_id=item_id, payload=payload))
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        if db.get(ScenarioRecord, key):
            raise DuplicateScenario("Scenario identifier already exists") from exc
        raise
    except Exception:
        db.rollback()
        raise
    return key


def load(db: Session, key: str) -> Exchange:
    record = db.get(ScenarioRecord, key)
    if record is None or record.legacy:
        raise LookupError("Unknown canonical scenario")
    return Exchange(scenario=Scenario.model_validate_json(record.canonical_json),
                    fingerprint=record.fingerprint)


def catalog(db: Session):
    return db.execute(select(ScenarioRecord.scenario_id, ScenarioRecord.fingerprint)
                      .where(ScenarioRecord.legacy.is_(False)).order_by(ScenarioRecord.scenario_id)).mappings().all()


def items(db: Session, key: str, category: str):
    record = db.get(ScenarioRecord, key)
    if record is None or record.legacy:
        raise LookupError("Unknown canonical scenario")
    rows = db.scalars(select(ScenarioItem).filter_by(scenario_id=key, category=category)
                      .order_by(ScenarioItem.item_id))
    return [{"scenario_id": key, "id": row.item_id, "data": row.payload} for row in rows]
