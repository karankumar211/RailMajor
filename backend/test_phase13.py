from collections import Counter
from pathlib import Path
import json
from hashlib import sha256
import pytest
from fastapi.testclient import TestClient
from app.database.scenarios import store
from app.services.twin import repository
from app.domain.dispatch_plan import DispatchPlan
from experiments.optimization_exact import simple
from experiments.phase11.teacher import inputs,sequence,replay
from hybrid import engine as eng
from hybrid.api import app,slot,cache

def sample():
    a=simple(n=3)
    return a,eng.dispatch(*a,a[0].config.horizon,"EDD")["plan"]

def test_one_snapshot():
    a=inputs(25002)
    r=eng.recommend(a,learned=False)
    assert r["status"]=="VALIDATED_OPTIONS" and r["conflicts"]
    opts=r["options"]
    assert len(opts)==len({eng.signature(x["plan"]) for x in opts})==3
    assert [x["weighted"] for x in opts]==sorted(x["weighted"] for x in opts)
    for q in opts:
        report,reason=eng.gate(a,q["plan"])
        assert not reason and q["verdict"]=="VALID"
        assert report.validation_id==q["validation_id"]
        assert q["improvement_vs_edd"]==r["attempts"]["EDD"]["weighted"]-q["weighted"]
        assert q["snapshot"]==a[1].snapshot_fingerprint and q["changes"] and q["explanation"]
    assert r["regression"]["status"]=="ENTRY_SNAPSHOT_REQUIRED"

def test_regression_at_entry():
    s,_,_,p=inputs(25002)
    h=[]
    for event in sequence(s,"graph-25002"):
        h.append(event)
        if event.kind=="enter":break
    result=eng.providers.forecast((s,replay(s,h),tuple(h),p))
    assert "predicted_delay" in result

@pytest.mark.parametrize("key,value",[("state_version",55),("snapshot_fingerprint","f"*64),
    ("policy_fingerprint","f"*64),("horizon",100),("scenario_id","other")])
def test_stale_candidate(key,value):
    a,plan=sample()
    assert eng.gate(a,plan.model_copy(update={key:value}))[1]

def test_wrong_history():
    s,st,h,p=simple()
    r=eng.recommend((s,st,(),p))
    assert r["status"]=="UNSUPPORTED_INPUT" and not r["options"]

def test_duplicate():
    a,plan=sample()
    assert eng.signature(plan)==eng.signature(plan.model_copy(update=dict(
        algorithm="PPO",trains=tuple(reversed(plan.trains)))))
    def row(sig,cost):
        return dict(eligible=True,weighted=cost,schedule=sig)
    assert eng.rank({"EDD":row("a",1),"PPO":row("a",1),"CP":row("b",2),
                     "GNN":row("c",2)})==["EDD","CP","GNN"]

def test_timeout(monkeypatch):
    monkeypatch.setattr(eng.providers,"solve",lambda *_:(None,dict(native="UNKNOWN",termination="TIME_LIMIT")))
    r=eng.recommend(simple(n=3),False)
    assert r["fallback"] and r["options"][0]["verdict"]=="VALID"
    assert not r["attempts"]["CP"]["eligible"]

def test_unavailable(monkeypatch):
    def missing(*args):raise OSError("not installed")
    for name in ("graph_hint","ppo_hint","forecast"):
        monkeypatch.setattr(eng.providers,name,missing)
    r=eng.recommend(simple())
    assert r["options"] and r["regression"]["status"]=="UNAVAILABLE"
    assert all(not r["attempts"][k]["eligible"] for k in ("PPO","GNN","GNN-CP","PPO-CP"))

def test_corruption(monkeypatch):
    a,plan=sample()
    bad=plan.model_copy(update=dict(trains=plan.trains[:-1]))
    monkeypatch.setattr(eng.providers,"ppo_hint",lambda *_:(bad,{}))
    r=eng.recommend(a)
    assert not r["attempts"]["PPO"]["eligible"] and not r["attempts"]["PPO-CP"]["eligible"]

@pytest.mark.parametrize("verdict",["INVALID","INDETERMINATE"])
def test_no_safe_fallback(monkeypatch,verdict):
    original=eng.validate
    monkeypatch.setattr(eng,"validate",lambda *args:original(*args).model_copy(update=dict(verdict=verdict)))
    r=eng.recommend(simple(),False)
    assert not r["options"] and r["status"]=="NO_FEASIBLE_RECOMMENDATION"

def test_solver_cost_mismatch(monkeypatch):
    a,plan=sample()
    monkeypatch.setattr(eng.providers,"optimize",lambda *_:(plan,dict(native="FEASIBLE",objective=-1)))
    assert eng.recommend(a,False)["attempts"]["CP"]["reason"]=="SOLVER_MISMATCH"

def test_repair(monkeypatch):
    a,plan=sample()
    t=plan.trains[-1].model_copy(update=dict(status="DEFERRED",occupations=(),planned_stops=(),holds=()))
    partial=plan.model_copy(update=dict(trains=(*plan.trains[:-1],t)))
    monkeypatch.setattr(eng.providers,"ppo_hint",lambda *_:(partial,{}))
    r=eng.recommend(a)
    assert not r["attempts"]["PPO"]["eligible"]
    repaired=r["attempts"]["PPO-CP"]
    assert repaired["eligible"] and repaired["evidence"]["hint"]=="PARTIAL_REPAIR"

def test_authenticated_readonly(db,controller_headers):
    s,st,h,p=inputs(25002)
    key=st.scenario_id
    store(db,s,key)
    for e in h:repository.accept(db,key,e)
    url=f"/api/v1/scenarios/{key}/recommendations"
    body=dict(version=1,snapshot=st.snapshot_fingerprint,learned=False)
    with TestClient(app) as c:
        assert c.post(url,json=body).status_code==401
        assert c.get(url+"/unknown").status_code==401
        c.headers.update(controller_headers)
        assert c.post(url,json=dict(body,version=2)).status_code==409
        assert c.post(url,json=dict(body,plan={})).status_code==422
        assert c.get(url+"/unknown").status_code==404
        with slot:assert c.post(url,json=body).status_code==429
        r=c.post(url,json=body).json()
        assert r["advisory"] and not r["approved"]
        q=r["options"][0]
        assert c.get(url+"/"+q["id"]).json()["option"]==q
        assert len(tuple(repository.journal(db,key,1)))==1 and repository.current(db,key)==st
        next_event=list(sequence(s,key))[1]
        repository.accept(db,key,next_event)
        assert c.get(url+"/"+q["id"]).status_code==409

def test_study():
    root=Path("experiments/phase13")
    cases=json.loads((root/"manifest.json").read_bytes())["cases"]
    assert len({c["operational"] for c in cases})==36
    assert list(Counter(c["family"] for c in cases).values())==[6]*6
    for c in cases:
        v=json.loads((root/"cases"/f"{c['seed']}.json").read_bytes())["result"]
        assert len(v["options"])<=3
        for q in v["options"]:
            assert q["verdict"]=="VALID" and q["snapshot"]==v["snapshot"]

def test_historical():
    for n in range(8,13):
        root=Path(f"experiments/phase{n}")
        for k,v in json.loads((root/"artifact_checksums.json").read_bytes()).items():
            assert sha256((root/k).read_bytes()).hexdigest()==v
