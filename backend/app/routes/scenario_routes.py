"""Controller-only immutable scenario API."""
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import ValidationError
from sqlalchemy.orm import Session
from app.auth.dependencies import require_controller
from app.database.db import get_db
from app.database import scenarios
from app.data.synthetic_generator import generate_scenario
from app.domain.scenario import Configuration, Exchange, Scenario
from app.schemas.schemas import ScenarioRequest, ScenarioResponse

router = APIRouter(prefix="/scenarios", tags=["Scenarios"], dependencies=[Depends(require_controller)])


def persist(db: Session, scenario: Scenario, key=None):
    try:
        key = scenarios.store(db, scenario, key)
    except scenarios.DuplicateScenario as exc:
        raise HTTPException(409, str(exc)) from exc
    return ScenarioResponse(scenario_id=key, fingerprint=scenario.fingerprint, status="INITIALIZED",
                            stats={"seed": scenario.config.seed, "trains": len(scenario.trains),
                                   "stations": len(scenario.stations),
                                   "platforms": sum(r.kind in ("platform", "loop") for r in scenario.resources),
                                   "blocks": sum(r.kind == "block" for r in scenario.resources),
                                   "conflicts_detected": 0, "recommendations_stored": 0,
                                   "analysis_performed": False})


@router.post("", response_model=ScenarioResponse)
def create(body: ScenarioRequest, db: Session = Depends(get_db)):
    config = Configuration(**body.model_dump(exclude={"scenario_id"}))
    try:
        scenario = generate_scenario(config)
    except ValidationError as exc:
        raise HTTPException(422, exc.errors(include_input=False, include_context=False)) from exc
    return persist(db, scenario, body.scenario_id)


@router.post("/import", response_model=ScenarioResponse)
def import_scenario(body: Exchange, db: Session = Depends(get_db)):
    return persist(db, body.scenario)


@router.get("")
def list_scenarios(db: Session = Depends(get_db)):
    return scenarios.catalog(db)


@router.get("/{scenario_id}", response_model=Exchange)
@router.get("/{scenario_id}/export", response_model=Exchange)
def export(scenario_id: str, db: Session = Depends(get_db)):
    try:
        return scenarios.load(db, scenario_id)
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc


Category = Literal["trains", "timetables", "movements", "disruptions", "conflicts", "recommendations"]


@router.get("/{scenario_id}/records/{category}")
def records(scenario_id: str, category: Category, db: Session = Depends(get_db)):
    try:
        return scenarios.items(db, scenario_id, category)
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc
