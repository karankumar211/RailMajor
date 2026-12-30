"""Synthetic controller-only planning. No acceptance or event-writing routes."""
from collections import OrderedDict
from threading import BoundedSemaphore
from time import monotonic
from fastapi import Depends,FastAPI,HTTPException
from pydantic import Field
from app.auth.dependencies import require_controller
from app.database.db import get_db
from app.domain.events import Event,TransitionError
from app.domain.infrastructure import Contract
from app.services.enrichment import derive,generate_scenario
from app.services.twin import repository
from .windows import Program,prepare,branch,VERSION
from .planner import plan_windows,verify_work,gate

app=FastAPI(title="Synthetic maintenance window review")
route="/api/v1/scenarios/{scenario_id}/maintenance"
slot=BoundedSemaphore(1)
cache=OrderedDict()

class Query(Contract):
    version:int=Field(strict=True,gt=0,le=500)
    snapshot:str=Field(pattern="^[0-9a-f]{64}$")
    program:Program

def research_policy(s):
    # Only previously stored synthetic corridors. A platform bank can have multiple tracks.
    expected=derive(generate_scenario(s.config))
    if len(expected.scenario.resources)!=len(s.resources):
        raise ValueError("PROFILE")
    for a,b in zip(expected.scenario.resources,s.resources):
        if a!=b and (a.kind!="platform" or b.capacity>8 or a.model_copy(update={"capacity":b.capacity})!=b):
            raise ValueError("RESOURCE_PROFILE")
    if expected.scenario.model_copy(update={"resources":s.resources})!=s:raise ValueError("PROFILE")
    return expected.policy

def process(key,user,db,q=None,option_id=None):
    if not slot.acquire(blocking=False):raise HTTPException(429,"Planning busy")
    try:
        uid=user.user_id
        s=repository.scenario_for(db,key)
        state=repository.current(db,key)
        if (len(s.trains)>30 or len(s.resources)>500 or len(s.arcs)>500 or len(s.disruptions)>100 or
            sum(len(t.route) for t in s.trains)>500 or state.state_version>500):
            raise HTTPException(422,"Scope too large")
        if option_id:
            record=cache.get((uid,key,option_id))
            if not record or record[0]<=monotonic():raise HTTPException(404,"Review unavailable")
            _,q,option=record
        if state.state_version!=q.version or state.snapshot_fingerprint!=q.snapshot:
            raise HTTPException(409,"Stale snapshot")
        history=tuple(Event.model_validate_json(e.body) for e in repository.journal(db,key,q.version))
        db.rollback()
        args=(s,state,history,research_policy(s))
        if option_id:
            requests=prepare(args,q.program)
            hypothetical,windows=branch(args,requests,[w["start"] for w in option["windows"]])
            report,reason=gate(hypothetical,option["plan"])
            if reason or report.validation_id!=option["validation_id"]:
                raise HTTPException(409,"Revalidation failed")
            verify_work(requests,windows,hypothetical[0],option["plan"])
            result=dict(advisory=True,authorized=False,version=VERSION,option=option,snapshot=q.snapshot)
        else:
            result=plan_windows(args,q.program)
        if repository.current(db,key)!=state or repository.scenario_for(db,key)!=s:
            raise HTTPException(409,"State advanced")
        if not option_id:
            for item in result["options"]:
                k=(uid,key,item["id"])
                cache[k]=(monotonic()+600,q,item)
                cache.move_to_end(k)
            while len(cache)>48:cache.popitem(last=False)
        return result
    except TransitionError as exc:
        raise HTTPException(exc.status,exc.code) from exc
    except ValueError as exc:
        raise HTTPException(422,"Unsupported scenario or request: "+str(exc)[:100]) from exc
    finally:
        slot.release()

@app.post(route+"/plan")
def plan(scenario_id:str,q:Query,user=Depends(require_controller),db=Depends(get_db)):
    return process(scenario_id,user,db,q=q)

@app.get(route+"/options/{option_id}")
def review(scenario_id:str,option_id:str,user=Depends(require_controller),db=Depends(get_db)):
    return process(scenario_id,user,db,option_id=option_id)
