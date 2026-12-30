"""Server-owned policy and journal. Neither operation commits a decision."""
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.auth.dependencies import require_controller
from app.database.db import get_db
from app.domain.dispatch_plan import DispatchPlan
from app.domain.events import Event
from app.domain.infrastructure import Contract, Positive
from app.services.twin import repository
from app.services.validation.validator import validate
from app.services.enrichment import trusted

router = APIRouter(prefix="/scenarios/{scenario_id}/plans", dependencies=[Depends(require_controller)])


class Assessment(Contract):
    plan: DispatchPlan
    version: Positive
    horizon: Positive
    historical: bool = False
    policy: Literal["standard","research-1"] = "standard"


@router.post("/validate")
@router.post("/evaluate-objective")
def assess(scenario_id: str, body: Assessment, db: Session = Depends(get_db)):
    scenario = repository.scenario_for(db,scenario_id)
    head = repository.current(db,scenario_id)
    if body.plan.scenario_id!=scenario_id or body.plan.fingerprint!=scenario.fingerprint:
        raise HTTPException(422,"Wrong scenario")
    if body.version!=head.state_version and not body.historical:
        raise HTTPException(409,"Historical version requires explicit historical assessment")
    state = repository.historical(db,scenario_id,body.version) if body.historical else head
    events = tuple(Event.model_validate_json(row.body)
                   for row in repository.journal(db,scenario_id,body.version))
    try:
        policy = trusted(scenario,body.policy)
    except ValueError as exc:
        raise HTTPException(422,str(exc)) from exc
    result = validate(scenario,state,body.plan,policy,events,body.horizon)
    stale = body.plan.state_version!=head.state_version or state!=head
    return {**result.model_dump(), "historical":body.historical, "stale":stale,
            "current_valid":result.verdict=="VALID" and not stale and not body.historical}
