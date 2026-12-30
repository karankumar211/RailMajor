import json
from hashlib import sha256
import numpy as np
import pytest
from fastapi.testclient import TestClient
from app.services.twin import repository
from app.database.scenarios import store
from experiments.phase12.common import ROOT,factory,inputs,rollout,SCALE
from experiments.phase9.runner import shocks,simple
from railway_rl.environment import Settings,RailEnv,N
from railway_rl import service
from railway_rl.api import app,slot

def first(obs,mask):
    return np.flatnonzero(mask)[0]

def test_reset_invalid_and_cancel():
    e=RailEnv(factory)
    try:
        x,meta=e.reset(seed=36000)
        mask=e.action_masks()
        assert e.observation_space.contains(x) and mask.any()
        with pytest.raises(ValueError):e.step(N)
        assert e.illegal==1 and np.array_equal(mask,e.action_masks())
        y,other=e.reset(seed=36000)
        assert np.array_equal(x,y) and meta==other and np.array_equal(mask,e.action_masks())
    finally:e.close()

def test_deterministic_rewards():
    a,c=factory(36000,{})
    x,y=[rollout(a,c,first) for _ in range(2)]
    assert x["final"]==y["final"] and x["actions"]==y["actions"]
    assert x["valid"] and x["reward"]*SCALE==pytest.approx(-x["weighted"])
    assert x["blocked"]["HEADWAY"] and x["blocked"]["CAPACITY"]
    assert all(r<=0 for r in x["rewards"])

def test_disruption():
    r=rollout(*factory(36005,{}),first)
    assert r["blocked"]["RESTRICTION"] and r["verdict"]=="VALID"

def test_hidden_future():
    args=inputs(36000)
    def before(hidden):
        cfg=Settings(stochastic=True,run_extra=0,dwell_extra=0,release_extra=0,unexpected=hidden)
        e=RailEnv(lambda *_:(args,cfg))
        try:
            obs,meta=e.reset(seed=5)
            assert meta["time"]<240
            return obs,e.action_masks()
        finally:e.close()
    for x,y in zip(before(()),before(shocks(5,True))):
        assert np.array_equal(x,y)

def test_random_duration_rejected():
    with pytest.raises(ValueError):
        RailEnv(lambda *_:(inputs(36000),Settings(stochastic=True))).reset()

@pytest.mark.parametrize("cfg,status",[(Settings(horizon=1),"HORIZON_LIMITED"),(Settings(events=1),"TIMEOUT")])
def test_unfinished_penalty(cfg,status):
    e=RailEnv(lambda *_:(inputs(36000),cfg))
    try:
        e.reset()
        total=0
        while True:
            _,r,t,u,info=e.step(int(np.flatnonzero(e.action_masks())[0]))
            total+=r
            if t or u:break
        assert u and not t and not info["valid"] and info["unfinished"] and info["status"]==status
        assert total<-20
        with pytest.raises(RuntimeError):e.step(0)
    finally:e.close()

def test_partition_and_selection():
    rows=json.loads((ROOT/"partitions.json").read_bytes())
    assert len({r["operational"] for r in rows})==len(rows)==len({r["seed"] for r in rows})
    assert all(r["seed"]<50000 for r in rows)
    assert {r["family"] for r in rows if r["part"]=="test"}=={r["family"] for r in rows if r["part"]=="train"}
    selection=json.loads((ROOT/"selection.json").read_bytes())
    assert min(selection["validation"],key=lambda x:x["mean"])==selection["chosen"]

def test_registry_and_determinism():
    import torch
    torch.set_num_threads(1)
    args,cfg=factory(36002,{})
    p=service.active()[1]
    a,b=[rollout(args,cfg,p) for _ in range(2)]
    assert a["valid"] and a["final"]==b["final"] and not a["illegal"]
    with pytest.raises(ValueError): service.load_policy(b"bad","0"*64)

def test_fallback(monkeypatch):
    monkeypatch.setattr(service,"PIN","0"*64)
    r=service.propose(inputs(36000))
    assert r["fallback_reason"] and r["method"]=="EDD" and r["validation"]=="VALID"

def test_unsupported():
    assert "plan" not in service.propose(inputs(36001,True))

def test_controller_scope(db,controller_headers):
    s,st,h,p=inputs(36000)
    key=st.scenario_id
    store(db,s,key)
    for e in h:repository.accept(db,key,e)
    url=f"/api/v1/scenarios/{key}/rl/proposal"
    q=dict(version=1,snapshot=st.snapshot_fingerprint)
    with TestClient(app) as client:
        assert client.post(url,json=q).status_code==401
        client.headers.update(controller_headers)
        assert client.get("/api/v1/rl/models").status_code==200
        assert client.post(url,json=dict(q,path="other")).status_code==422
        assert client.post(url,json=dict(q,snapshot="0"*64)).status_code==409
        assert client.post(url,json=dict(q,version=2)).status_code==409
        with slot:
            assert client.post(url,json=q).status_code==429
        answer=client.post(url,json=q).json()
        assert answer["advisory"] and not answer["approved"] and answer["validation"]=="VALID"
        assert answer["method"]=="MaskedPPO" and answer["plan"]["algorithm"]=="MaskedPPO"
    assert repository.current(db,key)==st and len(tuple(repository.journal(db,key,1)))==1

@pytest.mark.parametrize("phase",[8,9,10,11])
def test_history(phase):
    root=ROOT.parent/f"phase{phase}"
    m=json.loads((root/"artifact_checksums.json").read_bytes())
    assert all(sha256((root/k).read_bytes()).hexdigest()==v for k,v in m.items())

def test_full_episode_trace():
    from simulation.service import Episode
    args,cfg=factory(36003,{})
    reference=Episode(*args,cfg).run()
    actual=service.conventional(args)
    assert actual["final"]==reference["final"]
    assert actual["weighted"]==reference["metrics"]["weighted"]

def test_all_registered_training_rewards():
    for path in (ROOT/"training").glob("*/*.json"):
        run=json.loads(path.read_bytes())
        assert run["sha"]==sha256(path.with_suffix(".pt").read_bytes()).hexdigest()
        for r in run["episodes"]:
            if r["valid"]:
                assert r["reward"]*SCALE==pytest.approx(-r["weighted" if run["weighted"] else "total"])
            else:
                assert r["status"]!="COMPLETED" or r["verdict"]!="VALID"

def test_terminal_without_request():
    e=RailEnv(lambda *_:(simple(n=2,spacing=10),Settings(profile="fixture",horizon=1)))
    try:
        e.reset(seed=0)
        while True:
            obs,reward,t,u,info=e.step(first(None,e.action_masks()))
            if t or u:break
        assert not info["valid"] and info["unfinished"] and u
    finally:e.close()

def test_invalid_candidate_withheld(monkeypatch):
    from railway_rl import environment
    original=environment.validate
    def invalid(*args):
        return original(*args).model_copy(update={"verdict":"INDETERMINATE"})
    monkeypatch.setattr(environment,"validate",invalid)
    monkeypatch.setattr(service,"validate",invalid)
    answer=service.propose(inputs(36001))
    assert "plan" not in answer and answer["diagnostic"]
