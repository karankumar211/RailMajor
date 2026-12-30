"""Advisory, bounded optimization only. No user-supplied plans or constraints."""
from threading import BoundedSemaphore
from typing import Literal
from fastapi import APIRouter,Depends,HTTPException
from sqlalchemy.orm import Session
from app.auth.dependencies import require_controller
from app.database.db import get_db
from app.domain.events import Event
from app.domain.infrastructure import Positive
from app.services.enrichment import trusted
from app.services.twin import repository
from app.services.optimization.service import optimize
from app.services.optimization.contracts import Config,VERSION

router=APIRouter(tags=["Optimization"],dependencies=[Depends(require_controller)])
slots=BoundedSemaphore(1)


class Request(Config):
    version: Positive
    profile: Literal["standard","research-1"]="research-1"
    historical: bool=False


@router.get("/optimization/configurations")
def configurations():
    return dict(model=VERSION,request=Request.model_json_schema(),concurrency=1,
                limitations=["rolling mode uses baselines only","no controller execution"])


@router.post("/scenarios/{scenario_id}/optimization/cp-sat")
@router.post("/scenarios/{scenario_id}/optimization/compare")
def assessment(scenario_id:str,body:Request,db:Session=Depends(get_db)):
    if not slots.acquire(blocking=False):
        raise HTTPException(429,"Optimization already running")
    try:
        s=repository.scenario_for(db,scenario_id)
        head=repository.current(db,scenario_id)
        if body.version!=head.state_version and not body.historical:
            raise HTTPException(409,"Request explicit historical mode")
        if (body.version>500 or len(s.trains)>60 or sum(len(t.route) for t in s.trains)>400
                or len(s.resources)>500 or len(s.disruptions)>100 or len(s.arcs)>500):
            raise HTTPException(422,"Online assessment size limit")
        state=repository.historical(db,scenario_id,body.version) if body.historical else head
        if not state.simulation_time<body.horizon<=s.config.horizon:
            raise HTTPException(422,"Invalid horizon")
        try:
            p=trusted(s,body.profile)
        except ValueError as exc:
            raise HTTPException(422,str(exc)) from exc
        events=tuple(Event.model_validate_json(r.body) for r in repository.journal(db,scenario_id,body.version))
        cfg=Config.model_validate(body.model_dump(exclude={"profile","version","historical"}))
        db.rollback()
        result=optimize(s,state,events,p,cfg)
        latest=repository.current(db,scenario_id)
        v=result["fallback"]["report"] if result["fallback"] else result["report"]
        result.update(stale=state!=latest,historical=body.historical,
                      eligible=bool(result["selected"] and not body.historical and state==latest and
                                    cfg.mode=="full" and v and v.verdict=="VALID" and v.metrics.full_scope))
        return result
    finally:
        slots.release()
