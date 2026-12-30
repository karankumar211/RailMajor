"""Controller-authorized assessment and short-lived read-only review."""
from collections import OrderedDict
from threading import BoundedSemaphore, Lock
from time import monotonic
from fastapi import FastAPI,Depends,HTTPException
from pydantic import Field
from app.auth.dependencies import require_controller
from app.database.db import get_db
from app.domain.events import Event,TransitionError
from app.domain.infrastructure import Contract
from app.services.enrichment import trusted
from app.services.twin import repository
from .engine import recommend,gate,check

app=FastAPI(title="RailOpt advisory recommendations")
route="/api/v1/scenarios/{scenario_id}/recommendations"
slot=BoundedSemaphore(1)
cache=OrderedDict()
lock=Lock()

class Scope(Contract):
    version:int=Field(gt=0,le=500,strict=True)
    snapshot:str=Field(pattern="^[a-f0-9]{64}$")
    learned:bool=Field(default=True,strict=True)

def request(db,key,user,q=None,rid=None):
    if not slot.acquire(blocking=False):raise HTTPException(429,"Busy")
    try:
        owner=user.user_id
        s=repository.scenario_for(db,key)
        if (len(s.trains)>30 or len(s.resources)>500 or len(s.arcs)>500 or len(s.disruptions)>100
                or sum(len(t.route) for t in s.trains)>500):
            raise HTTPException(422,"Assessment limit")
        st=repository.current(db,key)
        if st.state_version>500:raise HTTPException(422,"History limit")
        if rid:
            with lock:entry=cache.get((owner,key,rid))
            if not entry or entry[0]<=monotonic():raise HTTPException(404,"Review unavailable")
            _,option,conflicts=entry
            version,snapshot=option["state_version"],option["snapshot"]
        else:
            version,snapshot=q.version,q.snapshot
        if (version,snapshot)!=(st.state_version,st.snapshot_fingerprint):
            raise HTTPException(409,"Stale snapshot")
        h=tuple(Event.model_validate_json(e.body) for e in repository.journal(db,key,version))
        db.rollback()
        args=(s,st,h,trusted(s,"research-1"))
        if rid:
            check(args)
            report,reason=gate(args,option["plan"])
            if reason or report.validation_id!=option["validation_id"]:
                raise HTTPException(409,"Review failed revalidation")
            answer=dict(advisory=True,approved=False,option=option,conflicts=conflicts)
        else:
            answer=recommend(args,q.learned)
        if repository.current(db,key)!=st or repository.scenario_for(db,key)!=s:
            raise HTTPException(409,"State advanced")
        if not rid:
            with lock:
                for item in answer["options"]:
                    cache[owner,key,item["id"]]=(monotonic()+600,item,answer["conflicts"])
                    cache.move_to_end((owner,key,item["id"]))
                while len(cache)>96:cache.popitem(last=False)
        return answer
    except TransitionError as exc:
        raise HTTPException(exc.status,exc.code) from exc
    except ValueError as exc:
        raise HTTPException(422,"Unsupported input") from exc
    finally:
        slot.release()

@app.post(route)
def generate(scenario_id:str,q:Scope,user=Depends(require_controller),db=Depends(get_db)):
    return request(db,scenario_id,user,q=q)

@app.get(route+"/{recommendation_id}")
def review(scenario_id:str,recommendation_id:str,user=Depends(require_controller),db=Depends(get_db)):
    return request(db,scenario_id,user,rid=recommendation_id)

