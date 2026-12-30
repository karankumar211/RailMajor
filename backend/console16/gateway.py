"""Development composition. Leave historical ASGI applications and research code intact."""
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, Depends, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.routing import APIRoute
from app.main import app as core
from app.database.db import SessionLocal, get_db, engine
from app.database.scenarios import store
from app.database.models import ScenarioRecord, TwinHead
from app.auth.dependencies import require_controller
from app.domain.events import Event
from app.domain.disruptions import Disruption
from app.domain.infrastructure import Contract, Positive, Seconds
from app.domain.scenario import Scenario
from app.services.twin import repository
from app.services.twin.reducer import replay
from app.services.dispatch.policies import Policy
from app.services.enrichment import trusted
from hybrid.engine import detect, check
from hybrid import api as hybrid
from maintenance import api as maintenance
from decision_audit import api as audit
from simulation import api as sim
from prediction import api as prediction
from railway_rl import api as rl
from graph_learning import api as graph
from experiments.phase14.study import inputs
from .research import results

ROOT = Path(__file__).resolve().parents[2]
DIST = ROOT/"frontend"/"dist"
SEEDS = [27006,*range(27000,27006)]


def initialize(db):
    for seed in SEEDS:
        s,st,h,p = inputs(seed)
        key = st.scenario_id
        if not db.get(ScenarioRecord,key):
            store(db,s,key)
        if repository.scenario_for(db,key)!=s:
            raise RuntimeError("Development scenario mismatch")
        head = db.get(TwinHead,key)
        if head and seed!=SEEDS[0]:
            continue
        if seed == SEEDS[0]:
            cfg = sim.Settings(policy="EDD",horizon=86400,events=1000,profile="research-1")
            events = sim.Episode(s,st,h,p,cfg).run()["events"]
            entries = [i for i,e in enumerate(events) if e["kind"]=="enter"]
            h = [Event.model_validate(e) for e in events[:entries[1]+1]]
        existing = repository.journal(db,key,head.version) if head else []
        if [Event.model_validate_json(row.body) for row in existing] != list(h[:len(existing)]):
            continue
        for e in h[len(existing):]:
            repository.accept(db,key,e)


@asynccontextmanager
async def lifespan(_):
    if Path(engine.url.database).resolve() != ROOT/".console16"/"development.sqlite":
        raise RuntimeError("Use python -m console16.launch")
    async with core.router.lifespan_context(core):
        with SessionLocal() as db:
            audit.ledger.check_schema(db.connection())
            initialize(db)
        yield


app = FastAPI(title="RailOpt synthetic console",lifespan=lifespan)
app.add_exception_handler(ValueError,audit.invalid)
for module in (audit,hybrid,maintenance,sim,prediction,graph,rl):
    for route in module.app.routes:
        if isinstance(route,APIRoute):
            app.router.routes.append(route)


@app.get("/api/v1/console/catalog")
def catalog(user=Depends(require_controller)):
    return dict(username=user.username, scenarios=[dict(id=st.scenario_id,family=s.config.family,
        rolling=i==0) for i,(s,st,_,_) in enumerate(map(inputs,SEEDS))])


@app.get("/api/v1/console/research")
def research(user=Depends(require_controller)):
    return results()


def load(db,key):
    if key not in {f"graph-{n}" for n in SEEDS}:
        raise HTTPException(404,"Unknown development case")
    s = repository.scenario_for(db,key)
    st = repository.current(db,key)
    h = tuple(Event.model_validate_json(e.body) for e in repository.journal(db,key,st.state_version))
    return s,st,h,trusted(s,"research-1")


@app.get("/api/v1/console/{key}")
def view(key:str,user=Depends(require_controller),db=Depends(get_db)):
    s,st,h,p = load(db,key)
    report = detect(s,st,s.config.horizon,policy=check((s,st,h,p)))
    entries = []
    for i,e in enumerate(h):
        if e.kind in ("enter","depart"):
            snap = replay(s,h[:i+1])
            tid = e.payload.train_id
            entries.append(dict(version=i+1,snapshot=snap.snapshot_fingerprint,train=tid,
                index=next(x.stop_index for x in snap.positions if x.train_id==tid)))
    return dict(scenario=s,state=st,snapshot=st.snapshot_fingerprint,conflicts=report.conflicts,entries=entries)


class Trial(Contract):
    policy: Policy
    version: Positive
    snapshot: str
    block: str
    kind: Literal["track_closure","weather","none"]
    start: Seconds
    duration: Positive


@app.post("/api/v1/console/{key}/trial")
def trial(key:str,q:Trial,user=Depends(require_controller),db=Depends(get_db)):
    s,st,h,p = load(db,key)
    if (q.version,q.snapshot)!=(st.state_version,st.snapshot_fingerprint):
        raise HTTPException(409,"Snapshot changed")
    if q.kind!="none":
        if q.block not in {a.block for a in s.arcs} or q.start<st.simulation_time:
            raise HTTPException(422,"Choose a future interval on a corridor block")
        change = Disruption(id="lab",target=q.block,start=q.start,end=q.start+q.duration,
            kind=q.kind,runtime_percent=150 if q.kind=="weather" else None)
        s = Scenario.model_validate(dict(s.model_dump(),disruptions=(*s.disruptions,change)))
    if not sim.slots.acquire(blocking=False):
        raise HTTPException(429,"Simulation busy")
    try:
        db.rollback()
        rows = []
        for name in (q.policy,"EDD" if q.policy!="EDD" else "FCFS"):
            cfg = sim.Settings(policy=name,horizon=s.config.horizon,events=1000,attempts=30000,
                               replans=0,wall=5,profile="research-1")
            result = sim.Episode(s,replay(s,h),h,p,cfg).run()
            rows.append(dict(policy=name,status=result["status"],reason=result["reason"],
                metrics=result["metrics"],events=result["events"][len(h):],end=result["end"]))
        if repository.current(db,key)!=st:
            raise HTTPException(409,"Snapshot changed")
        return rows
    finally:
        sim.slots.release()


@app.get("/",include_in_schema=False)
def index():
    return FileResponse(DIST/"index.html",headers={"Cache-Control":"no-cache"})


@app.get("/favicon.svg",include_in_schema=False)
def favicon():
    return FileResponse(DIST/"favicon.svg")


app.mount("/assets",StaticFiles(directory=DIST/"assets",check_dir=False))
app.mount("/",core)
