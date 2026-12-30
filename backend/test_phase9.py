import pytest
import pyarrow as pa
import pyarrow.parquet as pq
from fastapi.testclient import TestClient
from app.database.models import TwinEvent
from app.database.scenarios import store
from app.services.twin import repository
from app.services.dispatch.calendar import Calendar,Slot
from app.services.dispatch.dispatcher import dispatch
from app.services.validation.contracts import digest
from app.domain.events import Event
from app.domain.disruptions import Disruption
from experiments.optimization_exact import simple,changed
from experiments.phase8.core import case
from experiments.phase9.dataset import tables,SCHEMA,validate_row
from experiments.phase9.exact import cases
from simulation.api import app,slots
from simulation.contracts import Settings,noise
from simulation.monitor import circular,minimum
from simulation.replay import replay
from simulation.reservations import cancel_unused
from simulation.service import Episode


@pytest.mark.parametrize("name,a,cfg,status,cost",list(cases()),ids=[x[0] for x in cases()])
def test_reference(name,a,cfg,status,cost):
    r = Episode(*a,cfg).run()
    assert r["status"]==status and r["metrics"]["weighted"]==cost
    assert not r["findings"]
    assert replay(a[0],r["events"]).snapshot_fingerprint==r["final"]
    assert all(isinstance(e["time"],int) for e in r["events"])
    assert all(y["time"]>=x["time"] for x,y in zip(r["events"],r["events"][1:]))
    if name=="unexpected-block":
        assert r["exposure"] and r["metrics"]["journeys"][0]["actual"]==30
    if name=="replan":
        assert len(r["calls"])==2
    if name=="rolling-30042":
        assert r["reason"]=="FALLBACK_UNAVAILABLE"


def test_atomic_rollback():
    s,_,_,p = simple(n=2)
    cal = Calendar(s,p,86400)
    first = Slot("T0","X",5,15,"DOWN")
    assert not cal.reserve([first])
    before = list(cal.rows["X"])
    assert cal.reserve([Slot("T1","PB",20,30,"DOWN"),Slot("T1","X",7,17,"DOWN")])
    assert not cal.rows["PB"] and cal.rows["X"]==before
    assert not cancel_unused(cal,"T1",1)
    assert not cancel_unused(cal,"T0",6)
    assert cancel_unused(cal,"T0",4)==[first]


def test_closed_wait_cycle():
    a = simple(n=2,spacing=0,reverse=True,capacity=1)
    s,_,events,p = changed(a,resources=[r.model_copy(update={"capacity":1}) for r in a[0].resources])
    h = list(events)
    for at,kind,tid,key in [(0,"release","T0","PA"),(0,"release","T1","PC"),
                            (5,"enter","T1","Y"),(15,"arrive","T1","PB")]:
        h.append(Event(scenario_id="demo",event_id=f"x{len(h)}",time=at,expected_version=len(h),
                       kind=kind,payload=dict(train_id=tid,resource_id=key)))
    state = replay(s,h)
    r = Episode(s,state,tuple(h),p).run()
    assert r["status"]=="DEADLOCKED" and r["waits"][-1]["cycles"]==[["T0","T1"]]
    assert {x["resource"] for x in r["metrics"]["journeys"]}=={"PA","PB"}


def test_cycle_and_future_release():
    assert circular([("a","b"),("b","a")])==[["a","b"]]
    assert circular([("a","b")])==[]
    r = Episode(*simple(n=2,spacing=0,headway=5)).run()
    assert r["status"]=="COMPLETED"
    assert any(w["until"] for w in r["waits"])


def test_stale_plan():
    a = simple()
    plan = dispatch(*a,86400)["plan"].model_copy(update={"state_version":42})
    r = Episode(*a,Settings(mode="fixed")).run(plan)
    assert r["reason"]=="STALE_OR_INVALID_PLAN" and len(r["events"])==1


def test_cancellation_and_watchdog():
    a = simple()
    assert Episode(*a,cancelled=lambda:True).run()["status"]=="CANCELLED"
    assert Episode(*a,Settings(wall=1e-12)).run()["status"]=="TIMEOUT"


def test_common_random_numbers():
    a = Settings(stochastic=True)
    b = a.model_copy(update={"policy":"STATIC"})
    assert noise(a,"T0",2,"run")==noise(b,"T0",2,"run")
    assert Episode(*simple(),a).run()["fingerprint"]==Episode(*simple(),a).run()["fingerprint"]


def test_replan_later_hold():
    from experiments.phase9.runner import designs
    a,cfg = list(designs("cp",32343))[2]
    r = Episode(*a,cfg).run()
    assert r["status"]=="COMPLETED" and not r["rejected"]


def test_independent_monitor():
    e = Episode(*simple(n=2))
    e.mon.used["X"].append(("T0",5,15,"DOWN",None))
    assert e.mon.check("T1","X",16,"DOWN",[])=="HEADWAY"
    assert e.mon.check("T1","X",17,"DOWN",[]) is None
    e.mon.active["T0"]=("X",1)
    with pytest.raises(ValueError):
        e.mon.verify(e.state)


def test_features_and_censoring(tmp_path):
    a = simple()
    r = Episode(*a,Settings(horizon=10)).run()
    data = tables(r,a[0])
    row = data["movement"][0]
    assert row["target_exit"] is None and row["censored"]
    with pytest.raises(ValueError):
        validate_row(dict(row,target_exit=12),{})
    with pytest.raises(ValueError):
        validate_row(dict(row,restrictions=["secret"]),{})
    for name,rows in data.items():
        file = tmp_path/(name+".parquet")
        t = pa.Table.from_pylist(rows,schema=SCHEMA[name])
        pq.write_table(t,file)
        assert pq.read_table(file).equals(t)


def test_hidden_information():
    a = simple()
    base = Settings(stochastic=True,run_extra=0,release_extra=0,dwell_extra=0)
    d = Disruption(id="future",target="X",kind="maintenance",start=7,end=13)
    runs = [Episode(*a,cfg).run() for cfg in (base,base.model_copy(update={"unexpected":(d,)}))]
    assert [x for x in runs[0]["decisions"] if x["time"]<7]==[x for x in runs[1]["decisions"] if x["time"]<7]
    assert runs[0]["uses"][1]["obs"]==runs[1]["uses"][1]["obs"]


def test_api_limits_and_isolation(db,controller_headers):
    s,st,h,p = simple()
    store(db,s,"demo")
    repository.accept(db,"demo",h[0])
    body = dict(profile="standard",version=1,snapshot=st.snapshot_fingerprint,horizon=86400)
    url = "/api/v1/scenarios/demo/simulation/"
    with TestClient(app) as c:
        assert c.post(url+"run",json=body).status_code==401
        c.headers.update(controller_headers)
        assert c.get("/api/v1/simulation/configurations").status_code==200
        for invalid in (dict(events=1001),dict(horizon=86401),dict(mode="fixed"),dict(version=300)):
            assert c.post(url+"run",json={**body,**invalid}).status_code==422
        assert c.post(url+"run",json=dict(body,snapshot="a"*64)).status_code==409
        assert c.post(url+"run",json=body).json()["results"][0]["completed"]==1
        assert len(c.post(url+"compare",json=body).json()["results"])==2
        with slots:
            assert c.post(url+"run",json=body).status_code==429
        assert db.query(TwinEvent).count()==1 and repository.current(db,"demo")==st


@pytest.mark.parametrize("kind,value,expected",[("ARRIVAL_DEVIATION",3,1),("ARRIVAL_DEVIATION",6,2),
                                               ("RESERVATION_INVALIDATED",1,2),("CONFLICT",1,2)])
def test_disclosed_trigger(kind,value,expected):
    cfg = Settings(mode="replan",cooldown=0,replans=1,deviation=5)
    r = Episode(*simple(),cfg,alerts=[(3,kind,"T0",value)]).run()
    assert len(r["calls"])==expected and r["status"]=="COMPLETED"
    assert r["triggers"][0]["time"]==3
