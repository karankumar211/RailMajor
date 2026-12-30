from threading import BoundedSemaphore
from fastapi import FastAPI,Depends,HTTPException
from pydantic import Field
from app.auth.dependencies import require_controller
from app.database.db import get_db
from app.domain.events import Event,TransitionError
from app.domain.infrastructure import Contract
from app.services.enrichment import trusted
from app.services.twin import repository
from .service import registry,propose

app=FastAPI(title="RailOpt research proposals",dependencies=[Depends(require_controller)])
slot=BoundedSemaphore(1)

class Scope(Contract):
    version:int=Field(strict=True,ge=1,le=500)
    snapshot:str=Field(pattern="^[0-9a-f]{64}$")

@app.get("/api/v1/rl/models")
def models():
    try:
        r=registry()
        return dict(id=r["id"],version=r["version"],scope=r["scope"],advisory=True)
    except (OSError,ValueError) as exc:
        raise HTTPException(503,"Registry unavailable") from exc

@app.post("/api/v1/scenarios/{scenario_id}/rl/proposal")
def proposal(scenario_id:str,q:Scope,db=Depends(get_db)):
    if not slot.acquire(blocking=False): raise HTTPException(429,"Busy")
    try:
        s=repository.scenario_for(db,scenario_id)
        if len(s.trains)>20 or len(s.resources)>500 or len(s.arcs)>500 or len(s.disruptions)>100 or sum(len(t.route) for t in s.trains)>500:
            raise HTTPException(422,"Assessment size")
        st=repository.current(db,scenario_id)
        if (q.version,q.snapshot)!=(st.state_version,st.snapshot_fingerprint):
            raise HTTPException(409,"Stale state")
        h=tuple(Event.model_validate_json(x.body) for x in repository.journal(db,scenario_id,q.version))
        db.rollback()
        answer=propose((s,st,h,trusted(s,"research-1")))
        if repository.current(db,scenario_id)!=st:raise HTTPException(409,"State advanced")
        return answer
    except TransitionError as exc:
        raise HTTPException(exc.status,exc.code) from exc
    except ValueError as exc:
        raise HTTPException(422,"Unsupported evidence") from exc
    finally:
        slot.release()
