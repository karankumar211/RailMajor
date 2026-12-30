"""Controller-only prediction process. Training and publication stay offline."""
from threading import BoundedSemaphore
from typing import Literal
from fastapi import FastAPI,Depends,HTTPException
from pydantic import Field
from app.auth.dependencies import require_controller
from app.database.db import get_db
from app.domain.infrastructure import Contract,ID
from app.domain.events import Event,TransitionError
from app.services.dispatch.policies import Policy
from app.services.twin import repository
from .service import assess
from .registry import catalog
from .trust import ACTIVE

app = FastAPI(title="RailOpt entry forecasts",dependencies=[Depends(require_controller)])
slots = BoundedSemaphore(2)


class Query(Contract):
    train: ID
    index: int=Field(ge=0,le=199,strict=True)
    policy: Policy
    task: Literal["runtime","delay"]


class Scope(Contract):
    version: int=Field(gt=0,le=500,strict=True)
    snapshot: str=Field(pattern="^[a-f0-9]{64}$")
    historical: bool=False


class Single(Scope):
    item: Query


class Batch(Scope):
    items: list[Query]=Field(min_length=1,max_length=20)


@app.get("/api/v1/prediction/models")
def models():
    try:
        return {k:dict(id=v["identifier"],active=k in ACTIVE,scope=v["scope"]) for k,v in catalog().items()}
    except (ValueError,OSError) as exc:
        raise HTTPException(503,"Registry unavailable") from exc


def request(key,body,queries,db):
    if not slots.acquire(blocking=False):
        raise HTTPException(429,"Prediction busy")
    try:
        s = repository.scenario_for(db,key)
        head = repository.current(db,key)
        if (len(s.trains)>60 or len(s.resources)>500 or len(s.disruptions)>100 or len(s.arcs)>500
                or sum(len(t.route) for t in s.trains)>500):
            raise HTTPException(422,"Assessment size")
        if body.version!=head.state_version and not body.historical:
            raise HTTPException(409,"Stale version")
        state = repository.historical(db,key,body.version) if body.historical else head
        if state.snapshot_fingerprint!=body.snapshot:
            raise HTTPException(409,"Stale snapshot")
        events = tuple(Event.model_validate_json(x.body) for x in repository.journal(db,key,body.version))
        db.rollback()
        rows = [assess(s,state,events,q.train,q.index,q.policy,q.task) for q in queries]
        stale = repository.current(db,key)!=state
        return dict(advisory=True,historical=body.historical,stale=stale,current=not stale and not body.historical,
                    predictions=rows)
    except TransitionError as exc:
        raise HTTPException(exc.status,exc.code) from exc
    finally:
        slots.release()


@app.post("/api/v1/scenarios/{scenario_id}/prediction/eta")
def eta(scenario_id:str,body:Single,db=Depends(get_db)):
    return request(scenario_id,body,[body.item],db)


@app.post("/api/v1/scenarios/{scenario_id}/prediction/batch")
def batch(scenario_id:str,body:Batch,db=Depends(get_db)):
    return request(scenario_id,body,body.items,db)
