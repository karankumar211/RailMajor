import json
from hashlib import sha256
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from app.database.scenarios import store
from app.services.twin import repository
from app.services.twin.reducer import replay
from app.domain.dispatch_plan import DispatchPlan
from experiments.phase14.study import inputs,simple,A,ROOT
from maintenance.windows import Request,Program,prepare,place,branch
from maintenance.api import app,slot
from maintenance import planner

def request(**kw):
    return Request(**dict(dict(id="renew",resource="X",earliest=5,latest=60,duration=8,priority=3),**kw))

def bundle(*requests):
    return Program(requests=requests)

@pytest.mark.parametrize("kw",[dict(duration=0),dict(duration=True),dict(earliest=-1),dict(latest=10),
    dict(fixed_start=53),dict(priority=0),dict(mode="reduced"),dict(capacity=1),dict(mode="reduced",capacity=0)])
def test_contract(kw):
    with pytest.raises(ValueError):request(**kw)

def test_request_ids():
    with pytest.raises(ValueError):bundle(request(),request())
    with pytest.raises(ValueError):bundle()

@pytest.mark.parametrize("kw",[dict(resource="unknown"),dict(mode="reduced",capacity=1),dict(latest=10000000)])
def test_target(kw):
    with pytest.raises(ValueError):prepare(simple(),bundle(request(**kw)))

def test_exact_and_nonmutating():
    args=simple(n=2)
    before=args[1].model_dump_json()
    r=planner.plan_windows(args,bundle(request(fixed_start=6)))
    assert r["distinct"]==1 and not r["reference"]["eligible"]
    o=r["options"][0]
    assert o["windows"][0]["start"]==6 and o["windows"][0]["end"]==14
    assert o["verdict"]=="VALID" and o["completed"]==2 and o["scenario"]!=args[0].fingerprint
    assert args[1].model_dump_json()==before
    assert o["additional_weighted"]==o["weighted"]-r["reference"]["weighted"]

def test_occupied_and_future():
    args=simple(stage=2)
    key=args[1].positions[0].resource_id
    now=args[1].simulation_time
    a=request(resource=key,earliest=now,fixed_start=now)
    result=planner.plan_windows(args,bundle(a))
    assert result["proven_infeasible"] and result["options"]==[]
    result=planner.plan_windows(args,bundle(request(resource=key,earliest=now)))
    assert all(o["windows"][0]["start"]>now for o in result["options"])

def test_conflicting_jobs_and_adjacency():
    args=simple()
    a=request(fixed_start=6)
    b=request(id="other",fixed_start=13)
    r=planner.plan_windows(args,bundle(a,b))
    assert r["status"]=="INFEASIBLE" and not r["options"]
    c=request(id="other",fixed_start=14)
    assert place(args,(a,c),"early")[0]==(6,14)
    with pytest.raises(ValueError):branch(args,(a,b),(6,13))

def test_priority():
    args=simple()
    a=request(priority=8)
    b=request(priority=1,id="other")
    work=prepare(args,bundle(b,a))
    assert place(args,work,"early")[0]==(5,13)

def test_existing_commitment():
    args=inputs(26009)
    a=request(resource=A,earliest=1800,latest=5400)
    assert place(args,(a,),"early")[1]=="INFEASIBLE"
    with pytest.raises(ValueError):branch(args,(a,),(2000,))
    b=request(resource=A,earliest=5400,latest=6000)
    derived,_=branch(args,(b,),(5400,))
    assert derived[0].disruptions[:-1]==args[0].disruptions

def test_reduced():
    args=simple(n=3,capacity=3,spacing=20)
    a=request(resource="PB",mode="reduced",capacity=1)
    result=planner.plan_windows(args,bundle(a))
    assert result["options"]
    for o in result["options"]:
        w=o["windows"][0]
        assert w["capacity"]==1 and w["duration"]==8
        derived,rows=branch(args,(a,),(w["start"],))
        planner.verify_work((a,),rows,derived[0],o["plan"])
        with pytest.raises(ValueError):planner.verify_work((a,),[],derived[0],o["plan"])

def test_bad_snapshot():
    s,st,h,p=simple()
    with pytest.raises(ValueError):planner.plan_windows((s,st.model_copy(update={"state_version":3}),h,p),bundle(request()))

def test_placement_timeout():
    r=planner.plan_windows(simple(n=2),bundle(request()),window_budget=1e-9)
    assert r["status"]=="NO_FEASIBLE_OPTION_FOUND" and not r["proven_infeasible"]
    assert not r["options"] and r["reference"]

def test_solver_timeout(monkeypatch):
    monkeypatch.setattr(planner,"optimize",lambda *_:(None,dict(native="UNKNOWN",termination="TIME_LIMIT")))
    r=planner.plan_windows(simple(),bundle(request()))
    assert r["options"] and all(q["source"]!="CP" and q["verdict"]=="VALID" for q in r["options"])

@pytest.mark.parametrize("reason",["INVALID","INDETERMINATE"])
def test_validator_rejection(monkeypatch,reason):
    original=planner.gate
    def rejected(*args):
        report,_=original(*args)
        return report.model_copy(update={"verdict":reason}),reason
    monkeypatch.setattr(planner,"gate",rejected)
    r=planner.plan_windows(simple(),bundle(request()))
    assert not r["options"] and not r["reference"] and not r["proven_infeasible"]

def test_independent_revalidation():
    paths=list((ROOT/"cases").glob("*.json"))
    assert len(paths)==24
    for path in paths:
        args=inputs(int(path.stem))
        result=json.loads(path.read_bytes())["result"]
        requests=prepare(args,Program(requests=result["requests"]))
        assert len(result["options"])==3
        assert len({tuple(w["start"] for w in o["windows"]) for o in result["options"]})==3
        assert result["options"][0]["weighted"]==min(r["option"]["weighted"] for r in result["search"].values() if r["eligible"])
        assert all(o["fulfilled"]==len(requests) for o in result["options"])
        for o in result["options"]:
            derived,rows=branch(args,requests,tuple(w["start"] for w in o["windows"]))
            plan=DispatchPlan.model_validate(o["plan"])
            report,reason=planner.gate(derived,plan)
            assert not reason and report.validation_id==o["validation_id"] and o["weighted"]==report.metrics.weighted_delay
            planner.verify_work(requests,rows,derived[0],plan)

def test_api(db,controller_headers):
    s,st,h,p=inputs(26004)
    key=st.scenario_id
    store(db,s,key)
    for event in h:repository.accept(db,key,event)
    url=f"/api/v1/scenarios/{key}/maintenance/"
    q=dict(version=1,snapshot=st.snapshot_fingerprint,
        program=bundle(request(resource=A,earliest=1800,latest=7200,duration=600,fixed_start=3600)).model_dump(mode="json"))
    with TestClient(app) as c:
        assert c.post(url+"plan",json=q).status_code==401
        assert c.get(url+"options/other").status_code==401
        c.headers.update(controller_headers)
        assert c.post(url+"plan",json=dict(q,version=2)).status_code==409
        assert c.post(url+"plan",json=dict(q,snapshot="f"*64)).status_code==409
        assert c.post(url+"plan",json=dict(q,approve=True)).status_code==422
        with slot:assert c.post(url+"plan",json=q).status_code==429
        result=c.post(url+"plan",json=q).json()
        assert result["advisory"] and not result["authorized"]
        option=result["options"][0]
        assert c.get(url+"options/"+option["id"]).json()["option"]==option
        assert repository.current(db,key)==st and len(tuple(repository.journal(db,key,1)))==1

def test_preserved():
    for phase in range(8,14):
        root=ROOT.parent/f"phase{phase}"
        assert all(sha256((root/k).read_bytes()).hexdigest()==v
                   for k,v in json.loads((root/"artifact_checksums.json").read_bytes()).items())

def test_tampered_maintenance_and_plan():
    args=simple(n=2)
    a=request(fixed_start=6)
    derived,windows=branch(args,(a,),(6,))
    best,_=planner.schedule(args,2.)
    original=best[0]
    report,reason=planner.gate(derived,original)
    assert reason and report.verdict!="VALID"
    with pytest.raises(ValueError,match="WORK_CAPACITY"):
        planner.verify_work((a,),windows,derived[0],original)
    with pytest.raises(ValueError,match="WORK_MISMATCH"):
        planner.verify_work((a.model_copy(update=dict(duration=6)),),windows,derived[0],original)

def test_fixed_commitment_is_immutable():
    a=request(fixed_start=20)
    b=request(id="other",earliest=0,latest=70,duration=12,priority=2)
    args=simple(n=2)
    result=planner.plan_windows(args,bundle(a,b))
    assert result["options"]
    for option in result["options"]:
        w,z=option["windows"]
        assert (w["start"],w["end"])==(20,28)
        assert z["end"]<=20 or z["start"]>=28
