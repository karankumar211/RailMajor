"""Controller-only, assessment-only graph service."""
from threading import BoundedSemaphore
from fastapi import Depends,FastAPI,HTTPException
from pydantic import Field
from app.auth.dependencies import require_controller
from app.database.db import get_db
from app.domain.infrastructure import Contract
from app.domain.events import Event,TransitionError
from app.services.twin import repository
from app.services.enrichment import trusted
from .service import registry,infer,build

app=FastAPI(title="Precedence research",dependencies=[Depends(require_controller)])
slots=BoundedSemaphore(2)
route="/api/v1/scenarios/{scenario_id}/graph-learning/"

class Scope(Contract):
    version:int=Field(gt=0,le=500,strict=True)
    snapshot:str=Field(pattern="^[0-9a-f]{64}$")
    horizon:int=Field(default=86400,gt=0,le=86400,strict=True)
    historical:bool=False

@app.get("/api/v1/graph-learning/models")
def models():
    try:
        r=registry()
        return dict(id=r["id"],scope=r["scope"],advisory=True)
    except (ValueError,OSError) as exc:
        raise HTTPException(503,"Registry unavailable") from exc

def request(db,key,q,predict):
    if not slots.acquire(blocking=False): raise HTTPException(429,"Busy")
    try:
        s=repository.scenario_for(db,key)
        if len(s.trains)>60 or len(s.resources)>500 or len(s.arcs)>500 or len(s.disruptions)>100 or sum(len(t.route) for t in s.trains)>500:
            raise HTTPException(422,"Graph size")
        st=repository.historical(db,key,q.version) if q.historical else repository.current(db,key)
        if st.state_version!=q.version or st.snapshot_fingerprint!=q.snapshot:
            raise HTTPException(409,"Stale snapshot")
        events=tuple(Event.model_validate_json(x.body) for x in repository.journal(db,key,q.version))
        db.rollback()
        g=build(s,st,events,trusted(s,"research-1"),q.horizon)
        if len(g["pairs"])>2000 or len(g["edges"])>12000:
            raise HTTPException(422,"Candidate limit")
        result=infer(g,s.config) if predict else g
        if not q.historical and repository.current(db,key)!=st:
            raise HTTPException(409,"Snapshot advanced")
        return dict(result,historical=q.historical,advisory=True)
    except TransitionError as exc:
        raise HTTPException(exc.status,exc.code) from exc
    except ValueError as exc:
        raise HTTPException(422,"Unsupported evidence") from exc
    finally:
        slots.release()

@app.post(route+"graph")
def graph(scenario_id:str,q:Scope,db=Depends(get_db)):
    return request(db,scenario_id,q,False)

@app.post(route+"precedence")
def precedence(scenario_id:str,q:Scope,db=Depends(get_db)):
    return request(db,scenario_id,q,True)

