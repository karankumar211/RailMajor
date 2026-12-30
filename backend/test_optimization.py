import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.database.models import TwinEvent,User
from app.database.scenarios import store
from app.services.twin import repository
from app.services.optimization import service as svc
from app.services.optimization.contracts import Config
from app.services.dispatch.dispatcher import dispatch
from experiments.optimization_exact import references,simple
from experiments.solver_smoke import smoke
from experiments.validation_cases import restriction

CFG=Config(horizon=86400,seconds=.5)


def test_native():
    smoke()


@pytest.mark.parametrize("name,args,expected",list(references()),ids=lambda x:x if isinstance(x,str) else None)
def test_reference(name,args,expected):
    out=svc.optimize(*args,Config(horizon=86400,warm="COLD"))
    if expected is None:
        assert out["stats"]["native"]=="INFEASIBLE" and not out["plan"] and out["stats"]["bound"] is None
        return
    assert out["stats"]["exact"] and out["stats"]["absolute_gap"]==0
    assert out["stats"]["objective"]==out["stats"]["bound"]==expected
    assert out["report"].verdict=="VALID" and out["report"].metrics.weighted_delay==expected
    assert out["plan"].validation_status=="NOT_VALIDATED"
    assert out["plan"].configuration_fingerprint==out["configuration"]
    assert out["report"].policy_fingerprint==out["policy"]


@pytest.mark.parametrize("status",["UNKNOWN","MODEL_INVALID","INFEASIBLE"])
def test_native_without_solution(monkeypatch,status):
    monkeypatch.setattr(svc,"solve",lambda *args:(None,dict(native=status)))
    out=svc.optimize(*simple(),CFG)
    assert not out["plan"] and out["stats"]["native"]==status
    assert out["fallback"]["report"].verdict=="VALID" and out["selected"]!="CP-SAT"


def test_native_budget():
    out=svc.optimize(*simple(n=3),Config(horizon=86400,seconds=1e-7,warm="COLD"))
    assert out["stats"]["native"]=="UNKNOWN" and not out["stats"]["exact"]
    assert out["stats"]["relative_gap"] is None and out["fallback"]


@pytest.mark.parametrize("kwargs",[
    {"length":None},{"junction":True,"mapping":False},{"junction":True,"clearance":None}])
def test_unsupported(kwargs):
    out=svc.optimize(*simple(**kwargs),CFG)
    assert out["construction"]=="INPUT_REJECTED" and not out["selected"]


def test_incomplete_history_and_replay():
    s,st,h,p=simple(stage=2)
    for events in (h[:-1],h[::-1]):
        out=svc.optimize(s,st,events,p,CFG)
        assert out["construction"]=="INPUT_REJECTED" and not out["eligible"]


def test_rolling():
    out=svc.optimize(*simple(n=2),Config(horizon=9,mode="rolling"))
    assert out["construction"]=="UNSUPPORTED_MODE" and out["stats"] is None
    assert out["fallback"]["report"].verdict=="VALID" and not out["eligible"]
    assert len(out["fallback"]["report"].metrics.unfinished)==2


def test_limits_and_cancel():
    assert svc.optimize(*simple(),CFG,cancelled=lambda:True)["construction"]=="CANCELLED"
    out=svc.optimize(*simple(),Config(horizon=86400,max_variables=1))
    assert out["construction"]=="MODEL_FAILURE" and out["fallback"]["report"].verdict=="VALID"


@pytest.mark.parametrize("change",["omit","scope","version","policy","route","resource","dwell","overlap","active"])
def test_bad_extraction(monkeypatch,change):
    original=svc.extract
    args=simple(n=2,stage=2 if change=="active" else 0)
    def bad(*data):
        plan=original(*data)
        c,d=plan.trains
        rows=c.occupations
        if change=="omit":
            return plan.model_copy(update={"trains":(c,)})
        if change=="scope":
            return plan.model_copy(update={"scenario_id":"other"})
        if change=="version":
            return plan.model_copy(update={"state_version":32})
        if change=="policy":
            return plan.model_copy(update={"policy_fingerprint":"a"*64})
        if change=="route":
            c=c.model_copy(update={"selected_route":("CB","AB")})
        elif change=="active":
            c=c.model_copy(update={"occupations":rows[1:]})
        elif change=="overlap":
            c=c.model_copy(update={"occupations":d.occupations})
        else:
            change_row={"resource_id":"Y"} if change=="resource" else {"end":rows[0].start+1}
            c=c.model_copy(update={"occupations":(rows[0].model_copy(update=change_row),*rows[1:])})
        return plan.model_copy(update={"trains":(c,d)})
    monkeypatch.setattr(svc,"extract",bad)
    out=svc.optimize(*args,CFG)
    assert out["reason"]=="INDEPENDENT_REJECTION" and out["report"].verdict=="INVALID"
    assert out["selected"]!="CP-SAT" and out["fallback"]["report"].verdict=="VALID"


def test_invalid_fallback(monkeypatch):
    args=simple()
    invalid=dispatch(*args,86400)["plan"].model_copy(update={"trains":()})
    monkeypatch.setattr(svc,"dispatch",lambda *a:dict(status="STALLED",diagnostics=[],plan=None))
    monkeypatch.setattr(svc,"solve",lambda *a:(None,dict(native="UNKNOWN")))
    out=svc.optimize(*args,CFG,supplied=invalid)
    assert out["baselines"]["SUPPLIED"]["verdict"]=="INVALID" and not out["selected"]


def test_objective_discrepancy(monkeypatch):
    orig=svc.solve
    def mismatch(*args):
        solver,stats=orig(*args)
        stats["objective"]+=1
        return solver,stats
    monkeypatch.setattr(svc,"solve",mismatch)
    out=svc.optimize(*simple(),CFG)
    assert out["reason"]=="OBJECTIVE_MISMATCH" and out["selected"]!="CP-SAT"


def test_indeterminate_output(monkeypatch):
    original=svc.validate
    def uncertain(s,state,plan,*args):
        r=original(s,state,plan,*args)
        return r.model_copy(update={"verdict":"INDETERMINATE"}) if plan.algorithm=="CP-SAT" else r
    monkeypatch.setattr(svc,"validate",uncertain)
    out=svc.optimize(*simple(),CFG)
    assert out["reason"]=="INDEPENDENT_REJECTION" and out["fallback"]


def test_history_fingerprint_and_determinism():
    args=simple(n=2,stage=3)
    out=svc.optimize(*args,CFG)
    again=svc.optimize(*args,CFG)
    assert out["plan"]==again["plan"] and out["report"]==again["report"]
    assert out["model_hash"]==again["model_hash"] and out["hint_status"]=="VERIFIED"


def test_api(db,controller_headers,monkeypatch):
    s,state,h,p=simple()
    store(db,s,"demo")
    repository.accept(db,"demo",h[0])
    base="/api/v1/scenarios/demo/optimization/"
    body=dict(profile="standard",version=1,horizon=86400,seconds=.5)
    with TestClient(app) as client:
        assert client.post(base+"cp-sat",json=body).status_code==401
        client.headers.update(controller_headers)
        assert client.get("/api/v1/optimization/configurations").status_code==200
        for endpoint in ("cp-sat","compare"):
            out=client.post(base+endpoint,json=body).json()
            assert out["eligible"] and out["report"]["verdict"]=="VALID"
            assert len(out["baselines"])==5
        for invalid in (dict(seconds=100),dict(workers=100),dict(max_variables=999999),dict(validation_status="VALID"),
                        dict(profile="research-1"),dict(scenario_id="other"),dict(horizon=0)):
            assert client.post(base+"cp-sat",json={**body,**invalid}).status_code==422
        assert client.post(base.replace("demo","absent")+"cp-sat",json=body).status_code==404
        assert client.post(base+"cp-sat",json=dict(body,version=2)).status_code==409
        assert not client.post(base+"cp-sat",json=dict(body,historical=True)).json()["eligible"]
        assert db.query(TwinEvent).count()==1 and repository.current(db,"demo")==state
        heads=iter([state,state.model_copy(update={"state_version":2})])
        monkeypatch.setattr(repository,"current",lambda *args:next(heads))
        stale=client.post(base+"cp-sat",json=body).json()
        assert not stale["eligible"] and stale["stale"]
        db.query(User).one().role="viewer"
        db.commit()
        assert client.post(base+"cp-sat",json=body).status_code==403


def test_directional_entry_and_missing_threshold():
    from app.domain.conflicts import Separation
    s,st,h,p=simple(n=2,spacing=0,headway=0)
    rule=Separation(resource="X",basis="entry",directions=("DOWN","DOWN"),seconds=17)
    for threshold,expected in ((17,17),(None,None)):
        profile=p.model_copy(update={"headways":(rule.model_copy(update={"seconds":threshold}),)})
        result=svc.optimize(s,st,h,profile,CFG)
        if expected is None:
            assert result["construction"]=="INPUT_REJECTED" and not result["selected"]
        else:
            assert result["report"].verdict=="VALID" and result["stats"]["objective"]==expected


def test_invalid_resource_permissions():
    s,st,h,p=simple(length=101)
    result=svc.optimize(s,st,h,p,CFG)
    assert result["stats"]["native"]=="INFEASIBLE" and not result["selected"]


def test_untrusted_hint():
    args=simple()
    plan=dispatch(*args,86400)["plan"]
    result=svc.optimize(*args,CFG,supplied=plan.model_copy(update={"snapshot_fingerprint":"f"*64}))
    assert not result["baselines"]["SUPPLIED"]["matching"] and result["hint"]!="SUPPLIED"


def test_extraction_failure(monkeypatch):
    def fail(*args):
        raise ValueError("malformed assignment")
    monkeypatch.setattr(svc,"extract",fail)
    r=svc.optimize(*simple(),CFG)
    assert r["reason"]=="EXTRACTION_FAILURE" and r["fallback"]["report"].verdict=="VALID"


def test_historical_model_binding():
    args=simple(stage=3)
    s,state,h,p=args
    bad=state.model_copy(update={"simulation_time":state.simulation_time+1})
    r=svc.optimize(s,bad,h,p,CFG)
    assert r["reason"]=="REPLAY_MISMATCH" and not r["plan"]
