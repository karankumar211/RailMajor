from pathlib import Path
from io import BytesIO
import json
import joblib
import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from app.database.models import TwinEvent
from app.database.scenarios import store
from app.services.twin import repository
from experiments.optimization_exact import simple
from experiments.phase10.generate import JOBS,SPLITS,ledger,setup,ROOT,sha,Episode
from experiments.phase10.data import load
from experiments.phase10.train import options
from prediction.api import app,slots
from prediction import registry
from prediction.features import FEATURES,features,VERSION
from prediction.models import floor,fit,predict,baseline_fit,calibrate,interval
from prediction.service import extract,score,assess,diagnose


@pytest.fixture(scope="module")
def case():
    s,st,h,p = simple(stage=2)
    return s,st,h,"T0",0,"EDD"


@pytest.fixture
def row(case):
    return extract(*case)


def test_partition_disjoint():
    assert len({seed for _,seed in JOBS})==588
    assert max(i for k,i in JOBS)<50000
    data=json.loads((ROOT/"scenario_manifest.json").read_bytes())
    assert len({x["operational"] for x in data})==len(data)==588
    assert all((r["group"],r["seed"]) in JOBS for r in data)


@pytest.mark.parametrize("group",list(SPLITS))
def test_verified_dataset(group):
    d=load(group)
    assert d.seed.nunique()==SPLITS[group][1]
    assert d.family.nunique()==6
    assert (d.target_exit>d.available).all() and (d.target_runtime>=d.minimum).all()
    assert np.array_equal((d.offset+d.target_runtime).clip(lower=0),d.target_delay)
    assert set(FEATURES)<=set(d.columns) and not d.observation.duplicated().any()


def test_prior_integrity():
    for folder in ("phase8","phase9"):
        root = ROOT.parent/folder
        hashes=json.loads((root/"artifact_checksums.json").read_bytes())
        assert all(sha((root/k).read_bytes())==v for k,v in hashes.items())


@pytest.mark.parametrize("column",["episode","seed","train","block","scenario","target_exit","target_delay","family","final"])
def test_reject_leakage(row,column):
    with pytest.raises(ValueError):
        diagnose({**row,column:0})


def test_asof_and_censoring():
    from app.domain.disruptions import Disruption
    from simulation.contracts import Settings
    a=simple()
    cfg=Settings(horizon=9)
    r=Episode(*a,cfg).run()
    x=ledger(a[0],r,cfg)[0]
    assert x["target_exit"] is None and x["censored"] and x["target_runtime"] is None
    d=Disruption(id="future",kind="speed_limit",target="X",start=8,end=20,speed_kmh=10)
    args=(a[0],a[0].trains[0],0,"X",5)
    assert features(*args,5,"EDD",0,0,0,0,0,[d])==features(*args,5,"EDD",0,0,0,0,0)
    with pytest.raises(ValueError):
        features(*args,6,"EDD",0,0,0,0,0)


def test_extract_parity():
    from simulation.replay import replay
    from app.domain.events import Event
    a,cfg = setup("train",33001)
    r=Episode(*a,cfg).run()
    rows=ledger(a[0],r,cfg)
    events=[]
    checked=0
    for ev in r["events"]:
        events.append(Event.model_validate(ev))
        if ev["kind"]=="enter":
            expected=rows[checked]
            x=extract(a[0],replay(a[0],events),events,expected["train"],expected["index"],cfg.policy)
            assert x=={k:expected[k] for k in FEATURES}
            checked+=1
            if checked==12:
                break
    assert checked==12


def test_baselines_and_training_only():
    d=load("train").iloc[:300]
    p=baseline_fit(d)
    assert p["median"]==(d.target_runtime-d.minimum).median()
    spec=next(s for s in options("runtime") if s["id"]=="Forest-0-residual")
    with pytest.raises(ValueError):
        fit(d.assign(partition="test"),"runtime",spec)
    m1,m2=fit(d,"runtime",spec),fit(d,"runtime",spec)
    x=d[FEATURES].assign(policy="new")
    y=m1.predict(x)
    assert np.array_equal(y,m2.predict(x))
    buf=BytesIO()
    joblib.dump(m1,buf)
    buf.seek(0)
    assert np.array_equal(y,joblib.load(buf).predict(x))
    a,b=predict(d,"runtime",spec,m1,p)
    assert np.all(b>=floor(d,"runtime"))
    assert np.allclose(a,m1.predict(d[FEATURES])+d.minimum)


def test_calibrate_by_scenario():
    radii=calibrate([1,1,10,10],[2,2,3,3])
    assert radii["80"]==10 and radii["90"]>=radii["80"]
    assert interval(8,6,7)==(6,15)


@pytest.mark.parametrize("task",["runtime","delay"])
def test_registry_roundtrip(task):
    bundle=registry.load_model(task)
    assert bundle["info"]["task"]==task
    assert bundle["info"]["feature_schema"]==VERSION
    assert bundle["info"]["files"]["model.joblib"]==bundle["info"]["selection"]["ml"]["sha"]


def test_bad_registry(monkeypatch,tmp_path,row):
    (tmp_path/"model_registry.json").write_bytes(b"broken")
    monkeypatch.setattr(registry,"ROOT",tmp_path)
    with pytest.raises(ValueError):
        registry.load_model("runtime")
    assert score(row,"runtime",loader=registry.load_model)["status"]=="UNAVAILABLE"


def test_fallback(row):
    def missing(task):
        raise OSError
    r=score(row,"runtime",loader=missing)
    assert r["status"]=="BASELINE_FALLBACK" and r["prediction"]>=row["minimum"]
    for key,value in [("train_class","other"),("load",None),("policy","unknown")]:
        assert score({**row,key:value},"runtime")["status"]=="BASELINE_FALLBACK"
    for key,value in [("minimum",None),("speed",-1),("length",0),("index",-1)]:
        with pytest.raises(ValueError):
            score({**row,key:value},"runtime")
    with pytest.raises(ValueError):
        score(row,"runtime",units="minutes")


def test_stale_readonly(case):
    s,st,h,*args=case
    before=st.model_dump_json()
    assert assess(s,st,h[:-1],*args,"runtime")["status"]=="UNSUPPORTED"
    result=assess(*case,"runtime")
    assert result["predicted_arrival"]>=st.simulation_time+10
    assert st.model_dump_json()==before


def test_api(db,controller_headers,case):
    s,state,h,*_=case
    store(db,s,"demo")
    for ev in h:
        repository.accept(db,"demo",ev)
    body=dict(version=state.state_version,snapshot=state.snapshot_fingerprint)
    q=dict(train="T0",index=0,policy="EDD",task="runtime")
    url="/api/v1/scenarios/demo/prediction/"
    with TestClient(app) as client:
        assert client.get("/api/v1/prediction/models").status_code==401
        client.headers.update(controller_headers)
        assert client.get("/api/v1/prediction/models").status_code==200
        assert client.post(url+"eta",json=dict(body,item=q)).json()["predictions"][0]["predicted_runtime"]>=10
        assert client.post(url+"batch",json=dict(body,items=[q]*21)).status_code==422
        assert client.post(url+"batch",json=dict(body,items=[q,q])).status_code==200
        assert client.post(url+"eta",json=dict(body,item=q,snapshot="0"*64)).status_code==409
        assert client.post(url+"eta",json=dict(body,item=dict(q,model_path="x"))).status_code==422
        with slots,slots:
            assert client.post(url+"eta",json=dict(body,item=q)).status_code==429
        assert repository.current(db,"demo")==state and db.query(TwinEvent).count()==len(h)
