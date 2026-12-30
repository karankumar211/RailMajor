"""Advisory read-only generation. Eligibility is checked against a fresh server head."""
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.auth.dependencies import require_controller
from app.database.db import get_db
from app.domain.events import Event
from app.domain.infrastructure import Contract, Positive
from app.services.dispatch.dispatcher import dispatch
from app.services.dispatch.policies import Policy, POLICIES, Limits
from app.services.enrichment import trusted
from app.services.twin import repository

router=APIRouter(tags=["Dispatch"],dependencies=[Depends(require_controller)])


class Request(Contract):
    profile: Literal["standard","research-1"]="standard"
    version: Positive
    horizon: Positive
    historical: bool=False
    limits: Limits=Limits()


class Single(Request):
    policy: Policy


@router.get("/dispatch/policies")
def policies():
    return dict(policies=POLICIES,profiles=("standard","research-1"),defaults=Limits())


def run(db,key,body,names):
    s=repository.scenario_for(db,key)
    head=repository.current(db,key)
    if not body.historical and head.state_version!=body.version:
        raise HTTPException(409,"Stale selection")
    state=repository.historical(db,key,body.version) if body.historical else head
    if not state.simulation_time<body.horizon<=s.config.horizon:
        raise HTTPException(422,"Invalid horizon")
    try:
        profile=trusted(s,body.profile)
    except ValueError as exc:
        raise HTTPException(422,str(exc)) from exc
    events=tuple(Event.model_validate_json(r.body) for r in repository.journal(db,key,body.version))
    results={name:dispatch(s,state,events,profile,body.horizon,name,body.limits) for name in names}
    db.rollback()
    latest=repository.current(db,key)
    for out in results.values():
        out["stale"]=state!=latest
        out["historical"]=body.historical
        out["eligible"]=bool(not body.historical and not out["stale"] and out["status"]=="COMPLETE"
                             and out["report"] and out["report"].verdict=="VALID" and out["report"].metrics.full_scope)
    return results


@router.post("/scenarios/{scenario_id}/dispatch/baseline")
def baseline(scenario_id:str,body:Single,db:Session=Depends(get_db)):
    return run(db,scenario_id,body,(body.policy,))[body.policy]


@router.post("/scenarios/{scenario_id}/dispatch/compare")
def compare(scenario_id:str,body:Request,db:Session=Depends(get_db)):
    return run(db,scenario_id,body,POLICIES)
