from dataclasses import replace
import pytest
from fastapi.testclient import TestClient
from app.database.models import TwinEvent,User
from app.database.scenarios import store
from app.domain.events import Event
from app.domain.conflicts import Separation
from app.main import app
from app.services.twin import repository
from app.services.dispatch.dispatcher import dispatch, cycles, Limits, POLICIES
from app.services.dispatch.calendar import Calendar, Slot
from app.services.dispatch.policies import rank
from app.services.validation.validator import validate
from experiments.dispatch_fixtures import cases
from experiments.validation_cases import fixture, restriction


@pytest.mark.parametrize("name,args,limits,expected",list(cases()),ids=lambda v:v if isinstance(v,str) else None)
def test_template(name,args,limits,expected):
    result=dispatch(*args,"FCFS",limits)
    assert result["status"]==expected
    s,state,h,policy,end=args
    if result["plan"]:
        plan=result["plan"]
        assert len(plan.trains)==len(s.trains) and plan.validation_status=="NOT_VALIDATED"
        assert validate(s,state,plan,policy,h,end)==result["report"]
        assert result["report"].verdict=="VALID"
        assert bool(result["obligations"])==(expected=="HORIZON_LIMITED")
        if name in ("speed","weather","landing_closed","maintenance","opening"):
            row=plan.trains[0].occupations[1]
            if name=="speed":
                assert row.end-row.start==20
            elif name=="weather":
                assert row.end-row.start==15
            elif name=="landing_closed":
                assert row.end>=22
            else:
                assert row.start==(15 if name=="maintenance" else 5)
        if name=="loop_queue":
            assert any(x.resource_id=="PB" for t in plan.trains for x in t.occupations)
        if name=="held":
            assert plan.trains[0].holds[0].start==1
    else:
        assert result["diagnostics"] and not result["eligible"]


@pytest.mark.parametrize("policy,winner",[
    ("FCFS","T0"),("STATIC","T1"),("EDD","T0"),("DELAY","T1"),("AGING","T1")])
def test_order(policy,winner):
    s=fixture(2)[0]
    a,b=s.trains
    assert min(rank(policy,a,0,0,20,0,Limits()),rank(policy,b,0,5,20,10,Limits()))[4]==winner


def test_aging_and_ties():
    a=fixture()[0].trains[0]
    assert rank("AGING",a,0,1,30,0,Limits())[0]<rank("AGING",a,0,1,10,0,Limits())[0]
    assert rank("FCFS",a,0,0,0,0,Limits())<rank("FCFS",a.model_copy(update={"id":"Z"}),0,0,0,0,Limits())


def test_atomic_calendar():
    s,_,_,p,_,end=fixture()
    cal=Calendar(s,p,end)
    x=Slot("a","X",5,15,"DOWN")
    assert cal.reserve([x]) is None
    y=Slot("b","Y",6,15,"UP")
    z=replace(y,resource="X")
    assert cal.reserve([y,z]) and not cal.rows["Y"]
    assert cal.earliest(z).start==17
    assert cal.reserve([replace(z,start=17,end=27)],commit=False) is None
    assert cal.rows["X"]==[x]
    assert cal.reserve([y]) is None


def test_capacity_boundary():
    s,_,_,p,_,end=fixture(2,capacity=2)
    cal=Calendar(s,p,end)
    a=Slot("a","PB",5,10,"DOWN")
    assert not cal.reserve([a,replace(a,train="b")])
    assert cal.reserve([replace(a,train="c")]).code=="CAPACITY"
    assert not cal.reserve([replace(a,train="c",start=10,end=15)])


def test_directional_entry():
    s,_,_,p,_,end=fixture(headway=0)
    rule=Separation(resource="X",basis="entry",directions=("UP","DOWN"),seconds=20)
    cal=Calendar(s,p.model_copy(update={"headways":(rule,)}),end)
    cal.reserve([Slot("a","X",1,6,"UP")])
    assert cal.earliest(Slot("b","X",6,10,"DOWN")).start==21


def test_wait_dependencies():
    assert cycles([("a","b")])==[]
    assert cycles([("b","a"),("a","b")])==[["a","b"]]


def test_permitted_track_selection():
    from experiments.baseline_dispatch_benchmark import workload
    s,state,h,p,end=workload(0)
    result=dispatch(s,state,h,p,end)
    assert result["report"].verdict=="VALID"
    trains={t.id:t for t in s.trains}
    assert any(u.platform!=v.platform for c in result["plan"].trains
               for u,v in zip(c.planned_stops,trains[c.train_id].stops) if u.station==v.station)


def test_policy_binding():
    s,state,_,p,h,end=fixture()
    result=dispatch(s,state,h,p,end)
    plan=result["plan"]
    assert validate(s,state,plan,p.model_copy(update={"continued":"permit"}),h,end).verdict=="INVALID"


def test_dispatch_routes(db,controller_headers):
    s,state,_,p,h,end=fixture()
    store(db,s,"demo")
    repository.accept(db,"demo",h[0])
    base="/api/v1/scenarios/demo/dispatch/"
    body=dict(horizon=end,version=1,policy="FCFS")
    with TestClient(app) as client:
        assert client.post(base+"baseline",json=body).status_code==401
        client.headers.update(controller_headers)
        assert len(client.get("/api/v1/dispatch/policies").json()["policies"])==5
        assert client.post(base+"baseline",json=body).json()["eligible"]
        assert not client.post(base+"baseline",json=dict(body,horizon=9)).json()["eligible"]
        assert client.post(base+"baseline",json=dict(body,profile="research-1")).status_code==422
        assert client.post(base+"baseline",json=dict(body,validation_status="VALID")).status_code==422
        assert client.post(base+"baseline",json=dict(body,policy="unknown")).status_code==422
        assert client.post(base.replace("demo","unknown")+"baseline",json=body).status_code==404
        assert set(client.post(base+"compare",json=dict(horizon=end,version=1)).json())==set(POLICIES)
        assert repository.current(db,"demo")==state and db.query(TwinEvent).count()==1
        repository.accept(db,"demo",Event(scenario_id="demo",event_id="later",expected_version=1,time=1,kind="advance"))
        assert client.post(base+"baseline",json=body).status_code==409
        result=client.post(base+"baseline",json=dict(body,historical=True)).json()
        assert result["stale"] and not result["eligible"]
        db.query(User).one().role="viewer"
        db.commit()
        assert client.post(base+"baseline",json=body).status_code==403


def test_enriched_http_and_policy_isolation(db,controller_headers):
    from experiments.baseline_dispatch_benchmark import workload
    s,state,h,p,end=workload(0)
    key=state.scenario_id
    store(db,s,key)
    repository.accept(db,key,h[0])
    base=f"/api/v1/scenarios/{key}/"
    with TestClient(app) as client:
        client.headers.update(controller_headers)
        body=dict(policy="STATIC",profile="research-1",version=1,horizon=end)
        out=client.post(base+"dispatch/baseline",json=body).json()
        assert out["eligible"] and out["plan"]["validation_status"]=="NOT_VALIDATED"
        check=dict(plan=out["plan"],policy="research-1",version=1,horizon=end)
        fresh=client.post(base+"plans/validate",json=check).json()
        assert fresh["current_valid"] and fresh["validation_id"]==out["report"]["validation_id"]
        wrong=client.post(base+"plans/validate",json=dict(check,policy="standard")).json()
        assert not wrong["current_valid"] and wrong["verdict"]=="INVALID"
        assert client.post("/api/v1/simulations/what-if",json={"plan":out["plan"]}).status_code==422
        assert repository.current(db,key)==state


@pytest.mark.parametrize("verdict",["INVALID","INDETERMINATE"])
def test_gate_never_overrides_verdict(monkeypatch,db,controller_headers,verdict):
    from app.services.dispatch import dispatcher
    s,state,_,_,h,end=fixture()
    store(db,s,"demo")
    repository.accept(db,"demo",h[0])
    def withheld(*args):
        return validate(*args).model_copy(update={"verdict":verdict})
    monkeypatch.setattr(dispatcher,"validate",withheld)
    with TestClient(app) as client:
        client.headers.update(controller_headers)
        out=client.post("/api/v1/scenarios/demo/dispatch/baseline",
                        json=dict(horizon=end,version=1,policy="EDD")).json()
        assert out["status"]=="COMPLETE" and out["report"]["verdict"]==verdict and not out["eligible"]


def test_pending_after_horizon():
    s,state,_,p,h,_=fixture(n=2,spacing=40)
    result=dispatch(s,state,h,p,38)
    assert result["report"].verdict=="VALID"
    assert result["plan"].trains[1].status=="DEFERRED"
    assert result["obligations"]==("T1",)


def test_stale_on_final_read(monkeypatch,db,controller_headers):
    s,state,_,_,h,end=fixture()
    store(db,s,"demo")
    repository.accept(db,"demo",h[0])
    heads=iter((state,state.model_copy(update={"state_version":2})))
    monkeypatch.setattr(repository,"current",lambda *args:next(heads))
    with TestClient(app) as client:
        client.headers.update(controller_headers)
        out=client.post("/api/v1/scenarios/demo/dispatch/baseline",
                        json=dict(horizon=end,version=1,policy="EDD")).json()
        assert out["stale"] and not out["eligible"]
