import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.database.models import TwinEvent, User
from app.database.scenarios import store
from app.domain.dispatch_plan import Metric, Boundary
from app.domain.events import Event
from app.services.twin import repository
from app.services.conflicts.detector import detect
from app.services.validation.validator import validate, verify, compare_findings
from experiments.validation_cases import (fixture, examples, window, alter, edit, restriction,
                                          use, Separation, ValidationPolicy, unknown_headway)


@pytest.mark.parametrize("name,case,label,category",list(examples(0)),ids=lambda x:x if isinstance(x,str) else None)
def test_label(name,case,label,category):
    r = validate(*case)
    assert r.verdict==label
    if category:
        assert category in r.failed+r.unassessed
    assert len(r.coverage)==14


@pytest.mark.parametrize("spacing,expected",[(11,"INVALID"),(12,"VALID"),(13,"VALID")])
def test_historical_clearance(spacing,expected):
    # First block exited at 15. Train two is still pending and enters at 16,17 or 18.
    case = fixture(2,spacing,stage=3)
    # The second train must already be on its origin platform for a five-second dwell.
    s,state,plan,policy,events,h = case
    events = (*events[:3], Event(scenario_id="demo",event_id="other",expected_version=3,
               time=spacing,kind="release",payload=dict(train_id="T1",resource_id="PA")),
              events[3].model_copy(update={"expected_version":4}))
    from app.services.twin.reducer import replay
    state = replay(s,events)
    plan = plan.model_copy(update={"state_version":5,"snapshot_fingerprint":state.snapshot_fingerprint})
    r = validate(s,state,plan,policy,events,h)
    assert r.verdict==expected
    if expected=="INVALID":
        assert any(x.code=="SEPARATION" and x.evidence[0].source=="history" for x in r.violations)


@pytest.mark.parametrize("threshold,expected",[(12,"VALID"),(13,"INVALID")])
def test_direction_rule(threshold,expected):
    args = fixture(2,12)
    policy = ValidationPolicy(headways=(Separation(resource="X",basis="entry",
                                                   seconds=threshold,directions=("DOWN","DOWN")),))
    assert validate(*args[:3],policy,*args[4:]).verdict==expected


@pytest.mark.parametrize("spacing,expected",[(4,"INVALID"),(5,"VALID"),(6,"VALID")])
def test_junction_clearance(spacing,expected):
    args = fixture(3,spacing,parallel=True,junction=True,clearance=7,incompatible=True)
    # First and third arrivals are separated by 2*spacing. Traversal takes 3 s.
    assert validate(*args).verdict==expected


@pytest.mark.parametrize("mode,expected",[("permit","VALID"),("prohibit","INVALID"),("evidence","INDETERMINATE")])
def test_continuation(mode,expected):
    assert validate(*fixture(disruption=restriction("track_closure",6,8),continued=mode)).verdict==expected


def test_independence_and_precedence():
    args = unknown_headway(alter(fixture(),trains=()))
    s,state,plan,_,_,h = args
    result = validate(*args)
    assert result.verdict=="INVALID" and "headway" not in result.passed
    assert compare_findings(result,detect(s,state,h,plan))==dict(
        conflicts=0,verdict="INVALID",hard_codes=("MISSING_TRAIN",))
    incomplete = validate(*fixture(2,0,length=None))
    assert incomplete.verdict=="INVALID" and "compatibility" in incomplete.unassessed


def test_objective():
    args = alter(fixture(2,40,delay=7),objectives=(Metric(name="weighted_delay",value=0),))
    r = validate(*args)
    assert r.verdict=="VALID" and r.failed==("objective",)
    assert (r.metrics.total_delay,r.metrics.weighted_delay,r.metrics.mean_delay)==(14,21,7)
    assert r.violations[0].classification=="soft"
    assert r.metrics.completed==2 and r.metrics.full_scope
    omitted = validate(*alter(args,trains=()))
    assert not omitted.metrics.full_scope and omitted.metrics.total_delay is None
    held = validate(*window(fixture(),"DEFERRED"))
    assert held.metrics.deferred==1 and held.metrics.unfinished==("T0",)
    assert held.metrics.total_holding==3 and held.metrics.weighted_delay is None


def test_early_and_actual():
    from app.services.twin.reducer import replay
    args = fixture()
    s,state,plan,policy,events,h = args
    t = s.trains[0]
    future = tuple(x.model_copy(update={"arrival":x.arrival+5,"departure":x.departure+5}) for x in t.stops)
    s = s.model_copy(update={"trains":(t.model_copy(update={"stops":future}),)})
    state = replay(s,events)
    plan = plan.model_copy(update={"fingerprint":s.fingerprint,"snapshot_fingerprint":state.snapshot_fingerprint})
    r = validate(s,state,plan,policy,events,h)
    assert r.verdict=="VALID" and r.metrics.total_delay==0
    x = validate(*fixture(stage=6)).metrics.arrivals[0]
    assert x.actual==30 and x.proposed is None


def test_record_binding():
    args = fixture()
    r = validate(*args)
    assert verify(r,*args)
    assert r.model_dump_json()==validate(*args).model_dump_json()
    assert not verify(r,*alter(args,algorithm="different"))
    assert not verify(r,*args[:3],ValidationPolicy(continued="permit"),*args[4:])
    assert not verify(r,*fixture(stage=1))
    assert not verify(r.model_copy(update={"validation_id":"fake"}),*args)
    assert validate(*alter(args,snapshot_fingerprint="a"*64)).verdict=="INVALID"


def test_overlap_gap_boundary_and_active_removal():
    args = fixture()
    rows = args[2].trains[0].occupations
    for at,code in [(4,"OVERLAP"),(6,"TELEPORT")]:
        r = validate(*edit(args,occupations=(rows[0],use("X",at,15),*rows[2:])))
        assert code in {x.code for x in r.violations}
    r = validate(*edit(window(args),boundary=Boundary(resource_id="Y",stop_index=0)))
    assert "horizon" in r.failed
    r = validate(*edit(fixture(stage=2),occupations=rows[2:]))
    assert "occupation" in r.failed


def test_api(db,controller_headers):
    s,state,plan,policy,events,h = fixture()
    store(db,s,"demo")
    repository.accept(db,"demo",events[0])
    path = "/api/v1/scenarios/demo/plans/"
    body = dict(plan=plan.model_dump(mode="json"),version=1,horizon=h)
    with TestClient(app) as client:
        assert client.post(path+"validate",json=body).status_code==401
        client.headers.update(controller_headers)
        assert client.post(path+"validate",json={}).status_code==422
        for endpoint in ("validate","evaluate-objective"):
            response = client.post(path+endpoint,json=body)
            assert response.status_code==200 and response.json()["current_valid"]
        def submit(**kwargs):
            return client.post(path+"validate",json=dict(body,plan=dict(body["plan"],**kwargs)))
        assert submit(scenario_id="other").status_code==422
        assert submit(validation_status="VALID").status_code==422
        assert submit(trains=[]).json()["verdict"]=="INVALID"
        assert client.post("/api/v1/recommendations/r/decision",
                           json=dict(decision_type="ACCEPT",override_action={"plan":body["plan"]})).status_code==422
        assert client.post("/api/v1/simulations/what-if",json={"validation_id":"fake"}).status_code==422
        assert repository.current(db,"demo")==state and db.query(TwinEvent).count()==1
        repository.accept(db,"demo",Event(scenario_id="demo",event_id="next",kind="advance",time=1,expected_version=1))
        assert client.post(path+"validate",json=body).status_code==409
        r = client.post(path+"validate",json=dict(body,historical=True)).json()
        assert r["verdict"]=="VALID" and r["stale"] and not r["current_valid"]
        assert db.query(TwinEvent).count()==2
        db.query(User).one().role="viewer"
        db.commit()
        assert client.post(path+"validate",json=body).status_code==403



def test_proven_junction_overlap_dominates_missing_clearance():
    case = fixture(2,0,reverse=True,junction=True,incompatible=True,clearance=None)
    r = validate(*case)
    assert r.verdict=="INVALID"
    assert {x.code for x in r.violations} >= {"INCOMPATIBLE","MISSING_CLEARANCE"}


def test_exact_maintenance_evidence():
    r = validate(*fixture(disruption=restriction("maintenance",7,9)))
    issue = next(x for x in r.violations if x.category=="disruption")
    assert (issue.interval.start,issue.interval.end)==(7,9)


def test_nonholding_and_length():
    assert "holding" in validate(*window(fixture(can_hold=False),"HELD")).failed
    assert "compatibility" in validate(*fixture(length=101)).failed


def test_unmapped_pair_with_explicit_row():
    case = fixture(junction=True)
    j = case[3].junctions[0].model_copy(update={"movements":(("CB","BA"),)})
    r = validate(*case[:3],ValidationPolicy(junctions=(j,)),*case[4:])
    assert r.verdict=="INDETERMINATE" and "junction" in r.unassessed
