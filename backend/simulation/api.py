"""Read-only assessment ASGI entry point. Use existing controller credentials."""
from threading import BoundedSemaphore
from typing import Literal
from fastapi import FastAPI,Depends,HTTPException
from pydantic import Field
from app.auth.dependencies import require_controller
from app.database.db import get_db
from app.domain.infrastructure import Contract
from app.domain.events import Event,TransitionError
from app.services.enrichment import trusted
from app.services.twin import repository
from app.services.dispatch.policies import Policy
from .service import Episode,Settings,VERSION

app = FastAPI(title="RailOpt isolated assessment",dependencies=[Depends(require_controller)])
slots = BoundedSemaphore(1)


class Request(Contract):
    version: int=Field(ge=1,le=250,strict=True)
    snapshot: str=Field(pattern="^[a-f0-9]{64}$")
    profile: Literal["standard","research-1"]="research-1"
    historical: bool=False
    horizon: int=Field(gt=0,le=86400,strict=True)
    seed: int=Field(default=42,ge=0,le=2**31-1)
    policy: Policy="EDD"
    stochastic: bool=False
    events: int=Field(default=600,ge=1,le=1000)


@app.get("/api/v1/simulation/configurations")
def configurations():
    return dict(version=VERSION,request=Request.model_json_schema(),concurrency=1,
                scope="conventional online only",replans=0,advisory=True)


def assess(key,body,db,compare):
    if not slots.acquire(blocking=False):
        raise HTTPException(429,"Simulation busy")
    try:
        s = repository.scenario_for(db,key)
        head = repository.current(db,key)
        if body.version!=head.state_version and not body.historical:
            raise HTTPException(409,"Historical mode required")
        if (len(s.trains)>25 or len(s.resources)>150 or len(s.disruptions)>30 or len(s.arcs)>200
                or sum(len(t.route) for t in s.trains)>200):
            raise HTTPException(422,"Scenario size")
        state = repository.historical(db,key,body.version) if body.historical else head
        if body.snapshot!=state.snapshot_fingerprint:
            raise HTTPException(409,"Stale input")
        if not state.simulation_time<body.horizon<=s.config.horizon:
            raise HTTPException(422,"Horizon")
        events = tuple(Event.model_validate_json(r.body) for r in repository.journal(db,key,body.version))
        policy = trusted(s,body.profile)
        db.rollback()
        rows = []
        for name in ([body.policy,"FCFS" if body.policy!="FCFS" else "EDD"] if compare else [body.policy]):
            cfg = Settings(policy=name,seed=body.seed,stochastic=body.stochastic,horizon=body.horizon,
                           events=body.events,attempts=30000,replans=0,wall=5,
                           profile="fixture" if body.profile=="standard" else body.profile)
            r = Episode(s,state,events,policy,cfg).run()
            rows.append(dict(policy=name,status=r["status"],reason=r["reason"],events=len(r["events"]),
                fingerprint=r["fingerprint"],weighted=r["metrics"]["weighted"],completed=r["metrics"]["completed"],
                unfinished=r["metrics"]["unfinished"],findings=len(r["findings"])))
        return dict(advisory=True,stale=repository.current(db,key)!=state,historical=body.historical,results=rows)
    except TransitionError as exc:
        raise HTTPException(exc.status,exc.code) from exc
    except ValueError as exc:
        raise HTTPException(422,"Invalid simulation profile or input") from exc
    finally:
        slots.release()


@app.post("/api/v1/scenarios/{scenario_id}/simulation/run")
def run(scenario_id:str,body:Request,db=Depends(get_db)):
    return assess(scenario_id,body,db,False)


@app.post("/api/v1/scenarios/{scenario_id}/simulation/compare")
def compare(scenario_id:str,body:Request,db=Depends(get_db)):
    return assess(scenario_id,body,db,True)
