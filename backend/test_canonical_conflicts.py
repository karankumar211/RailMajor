"""Independent examples, metamorphic checks and differential interval tests."""
import random

import pytest
from pydantic import ValidationError
from fastapi.testclient import TestClient

from app.database.models import TwinEvent, User
from app.database.scenarios import store
from app.domain.conflicts import Junction, Policy, Separation, Wait
from app.domain.dispatch_plan import DispatchPlan, Occupation, TrainPlan
from app.domain.events import Event
from app.main import app
from app.services.conflicts.detector import detect
from app.services.conflicts.graph import graph, serialize, dependencies
from app.services.conflicts.projection import project, traversal
from app.services.conflicts.reconciliation import compare, reconcile
from app.services.twin import repository
from app.services.twin.reducer import reduce_event, replay
from experiments.digital_twin_stress import sequence
from experiments.conflict_detection_stress import (
    resource, use, scan, Disruption, generate_scenario, Configuration, labelled,
)


def fixture(family="opposing"):
    scenario = generate_scenario(Configuration(family=family))
    first = next(sequence(scenario, "a"))
    return scenario, reduce_event(scenario, None, first)


def change(s, state, kind, time, train=None, rid=None, source="synthetic"):
    return reduce_event(s, state, Event(
        scenario_id="a", event_id=f"e{state.state_version}", expected_version=state.state_version,
        kind=kind, time=time, source=source,
        payload=dict(train_id=train.id,resource_id=rid) if train else None))


def hits(rows, r=None, effects=(), policy=Policy(), horizon=100):
    args = ([r or resource()], rows, effects, 0, horizon, policy)
    result = scan(*args)
    assert result == scan(*args, exhaustive=True)
    return result[0]


def test_manually_labelled():
    scores = labelled()
    assert scores["detected"] == scores["expected"] == 5
    assert not scores["missed"] and not scores["unexpected"]


@pytest.mark.parametrize("start,end", [(-1,1),(0,0),(4,1),(3.5,5)])
def test_invalid_intervals(start,end):
    with pytest.raises(ValidationError):
        use("A",start,end)


@pytest.mark.parametrize("a,b,expected", [
    ((1,3),(4,8),None), ((1,4),(4,8),None), ((1,5),(3,8),(3,5)),
    ((2,7),(3,5),(3,5)), ((2,7),(2,7),(2,7)), ((0,None),(1,120),(1,100))])
def test_intersections(a,b,expected):
    rows = hits([use("A",*a),use("B",*b)])
    assert ([(x.start,x.end) for x in rows] == ([expected] if expected else []))


def test_same_train_and_independent_tracks():
    a,b = use("A",0,10),use("B",0,10,r="other")
    assert not scan([resource(),resource(name="other")],[a,a,b],[],0,20)[0]
    assert not hits([a,use("A",1,9)])
    assert hits([a,use("B",2,7)])[0].kind == "SAME_DIRECTION_OCCUPANCY"
    assert hits([a,use("B",2,7,direction="UP")])[0].kind == "OPPOSING_DIRECTION"


@pytest.mark.parametrize("gap,deficit", [(4,1),(5,0),(6,0)])
def test_clearance(gap,deficit):
    rows = hits([use("A",0,10),use("B",10+gap,30)],resource(headway=5))
    assert [x.headway_deficit for x in rows] == ([deficit] if deficit else [])


def test_directional_and_missing():
    rule = Separation(resource="R",basis="entry",seconds=12,directions=("DOWN","UP"))
    policy = Policy(headways=(rule,))
    a = use("A",0,4)
    assert hits([a,use("B",10,16,direction="UP")],policy=policy)[0].value == 10
    assert not hits([a,use("B",10,16)],policy=policy)
    missing = Policy(headways=(Separation(resource="R",seconds=None),))
    assert scan([resource()],[a],[],0,20,missing)[1][0].code=="MISSING_HEADWAY"


def test_capacity_demand_group():
    r = resource("loop",3)
    rows = [use("A",0,10,kind="loop",demand=2),use("B",0,4,kind="loop"),use("C",3,8,kind="loop")]
    c, = hits(rows,r)
    assert (c.start,c.end,c.value,c.required,c.capacity_excess,len(c.evidence)) == (3,4,4,3,1,3)


@pytest.mark.parametrize("kind,reason", [
    ("track_closure","TRACK_CLOSURE"), ("maintenance","MAINTENANCE_WINDOW"),
    ("platform_unavailable","PLATFORM_UNAVAILABLE")])
def test_closure_windows(kind,reason):
    r = resource("platform" if kind=="platform_unavailable" else "block")
    d = Disruption(id="d",target="R",kind=kind,start=4,end=7)
    assert not hits([use("A",7,9,kind=r.kind)],r,[d])
    c, = hits([use("A",3,9,kind=r.kind)],r,[d])
    assert (c.kind,c.reason,c.start,c.end)==(reason,"OCCUPIED_RESTRICTED",4,7)
    assert hits([use("A",4,9,kind=r.kind)],r,[d])[0].reason=="ENTRY_RESTRICTED"


def test_capacity_reduction():
    ds = [Disruption(id=f"d{i}",target="R",kind="capacity_reduction",start=2+i,end=8,capacity=2-i)
          for i in range(2)]
    c, = hits([use("A",0,10),use("B",0,10)],resource(capacity=3),ds)
    assert c.kind=="CAPACITY_REDUCTION" and (c.start,c.end,c.required)==(3,8,1)


@pytest.mark.parametrize("second,incompatible,expected", [(2,False,0),(2,True,1),(12,True,1),(13,True,0)])
def test_junction(second,incompatible,expected):
    m,n = ("a","b"), ("c","d")
    spec = Junction(resource="R",duration=10,clearance=3,movements=(m,n),
                    incompatible=((m,n),) if incompatible else ())
    rows = [use("A",0,10,kind="junction",movement=m),use("B",second,second+10,kind="junction",movement=n)]
    actual = hits(rows,resource("junction"),policy=Policy(junctions=(spec,)))
    assert len(actual)==expected and all(c.kind=="JUNCTION_INCOMPATIBILITY" for c in actual)


def test_junction_projection():
    s,state = fixture("normal")
    assert {g.resource for g in project(s,state,86400).gaps}=={"JNC_GZB","JNC_TDL"}
    pair = s.trains[0].route[:2]
    j = Junction(resource="JNC_GZB",duration=20,clearance=3,movements=(pair,),incompatible=())
    result = project(s,state,86400,policy=Policy(junctions=(j,)))
    assert any(u.movement==pair and u.end-u.start==20 for u in result.uses if u.kind=="junction")
    assert any(g.code=="UNMAPPED_MOVEMENT" for g in result.gaps)


def test_weather_and_speed():
    s,_ = fixture()
    r = resource().model_copy(update={"length_m":1000,"speed_kmh":60})
    ds = [Disruption(id="rain",target="R",start=1,end=110,kind="weather",runtime_percent=150),
          Disruption(id="wind",target="R",start=2,end=110,kind="weather",runtime_percent=120),
          Disruption(id="speed",target="R",start=65,end=120,kind="speed_limit",speed_kmh=30)]
    assert traversal(s.trains[0],r,0,ds)==180
    assert not hits([use("A",0,180)],effects=ds)


def test_projection_delay_and_horizon():
    s,state = fixture("single")
    train = s.trains[0]
    before = state.model_dump_json()
    result = project(s,state,s.config.horizon)
    blocks = [u for u in result.uses if u.train==train.id and u.kind=="block"]
    assert blocks[0].start==train.release+train.initial_delay
    assert blocks[-1].end==train.stops[-1].arrival+train.initial_delay
    assert all(t.actual_arrival is None for t in state.positions[0].times)
    assert before==state.model_dump_json()
    s,state = fixture()
    report = detect(s,state,5)
    c = next(c for c in report.conflicts if c.kind=="OPPOSING_DIRECTION")
    assert c.end==5 and c.continuing and c.evidence[0].end > 5


def test_unknown_hold():
    s,state = fixture()
    t = s.trains[0]
    st = change(s,state,"release",0,t,t.initial_position)
    st = change(s,st,"hold_start",1,t,t.initial_position)
    result = project(s,st,3000)
    row, = (u for u in result.uses if u.train==t.id)
    assert row.source=="observed" and row.end is row.estimate is None
    assert any(g.code=="UNKNOWN_HOLD_RELEASE" for g in result.gaps)


def test_completed_and_history():
    s,_ = fixture()
    events = list(sequence(s,"a"))
    done = replay(s,events[:next(i for i,e in enumerate(events) if e.kind=="complete")+1])
    assert not any(u.train==s.trains[0].id and u.source!="historical" for u in project(s,done,8000).uses)


def test_current_contradiction():
    s,st = fixture()
    for t in s.trains[:2]:
        st = change(s,st,"release",0,t,t.initial_position)
        st = change(s,st,"enter",0,t,s.arcs[0].block,"observation")
    report = detect(s,st,300)
    assert any(c.source=="observed" and c.kind=="OPPOSING_DIRECTION" for c in report.conflicts)
    assert len([u for u in report.intervals if u.train==s.trains[0].id])==1


def test_graph_identity_and_reconciliation():
    s,st = fixture()
    before = detect(s,st,86400)
    assert serialize(before)==serialize(detect(s,st,86400))
    g = graph(before)
    assert set(before.train_ids)<=set(g)
    assert any(g.number_of_edges(a,b)>1 for a,b in g.edges())
    assert len({d["conflict_id"] for *_,d in g.edges(data=True)})==len(before.conflicts)
    grouped = next(c for c in before.conflicts if len(c.train_ids)>2)
    assert set(g["conflict:"+grouped.conflict_id])==set(grouped.train_ids)
    after = detect(s,change(s,st,"advance",0),86400)
    assert before.stale(change(s,st,"advance",0))
    assert len(reconcile(before,after)["PERSISTENT"])==len(before.conflicts)
    assert before.conflicts[0].occurrence!=after.conflicts[0].occurrence
    assert reconcile(after,before)["SUPERSEDED"]
    assert reconcile(before,detect(s,st,5))["OUTSIDE_HORIZON"]
    c = before.conflicts[0]
    modified = c.model_copy(update={"start":c.start+1})
    shifted = before.model_copy(update={"conflicts":(modified,)+before.conflicts[1:]})
    assert reconcile(before,shifted)["UPDATED"]==[c.conflict_id]


def test_wait_for_cycle():
    s,state = fixture()
    a,b = s.trains[:2]
    for t in (a,b):
        state = change(s,state,"release",0,t,t.initial_position)
    one = Wait(train=a.id,resource=b.initial_position,source="observed")
    two = Wait(train=b.id,resource=a.initial_position,source="hypothetical")
    assert not dependencies(state,[one]).potential_cycles
    assert dependencies(state,[one,two]).potential_cycles==(tuple(sorted([a.id,b.id])),)


def make_plan(s,state,rows):
    t = s.trains[0]
    return DispatchPlan(scenario_id=state.scenario_id,fingerprint=s.fingerprint,state_version=state.state_version,
                        horizon=86400,algorithm="example",generation_status="PROPOSED",
                        trains=(TrainPlan(train_id=t.id,status="COMPLETED",selected_route=t.route,
                                          planned_stops=t.stops,occupations=tuple(
                                              Occupation(resource_id=k,start=a,end=b) for k,a,b in rows)),))


def test_plan_overlay():
    s,state = fixture()
    a = detect(s,state,86400)
    block = s.arcs[0].block
    plan = make_plan(s,state,[(block,38000,38001),(s.trains[0].stops[-1].platform,38001,38061)])
    b = detect(s,state,86400,plan)
    delta = compare(a,b)
    assert delta["changes"]["NEW"] and delta["changes"]["CLEARED"]
    assert any(c.kind=="TIMING_INCONSISTENCY" and c.source=="hypothetical" for c in b.conflicts)
    off = make_plan(s,state,[(s.arcs[2].block,0,1000)])
    assert any(c.kind=="ROUTE_INCONSISTENCY" for c in detect(s,state,86400,off).conflicts)
    assert reconcile(a,detect(s,state,86400,off))["UNKNOWN"]
    assert not delta["feasibility_assessed"]


@pytest.mark.parametrize("seed",range(12))
def test_differential(seed):
    rng = random.Random(seed)
    for _ in range(20):
        cap = rng.randint(1,4)
        r = resource("platform",cap,rng.randint(0,10))
        rows = []
        for j in range(20):
            a = rng.randrange(30)
            rows.append(use(str(j%13),a,a+rng.randint(1,10),kind="platform"))
        effects = [Disruption(id=f"d{i}",target=r.id,kind="capacity_reduction",capacity=rng.randrange(cap),
                              start=rng.randint(0,19),end=rng.randint(20,35)) for i in range(3)]
        args = ([r],rows,effects, rng.randrange(6),30)
        assert scan(*args)==scan(*args,exhaustive=True)


def test_conflict_api(db, controller_headers):
    s,state = fixture()
    store(db,s,"a")
    repository.accept(db,"a",next(sequence(s,"a")))
    base = "/api/v1/scenarios/a/conflicts"
    with TestClient(app) as client:
        assert client.get(base).status_code==401
        client.headers.update(controller_headers)
        before = repository.current(db,"a")
        result = client.get(base,params={"horizon":100,"conflict_type":"OPPOSING_DIRECTION"}).json()
        c = result["conflicts"][0]
        assert result["coverage"] and c["source"]=="projected"
        assert client.get(base+"/"+c["conflict_id"],params={"horizon":100}).status_code==200
        assert client.get(base+"/graph",params={"train":s.trains[0].id}).json()["edges"]
        assert client.get(base,params={"min_severity":100,"resource":"none"}).json()["conflicts"]==[]
        plan = make_plan(s,state,[(s.arcs[0].block,1000,2000)]).model_dump(mode="json")
        assert client.post(base+"/evaluate",json=plan).status_code==200
        assert client.post(base+"/compare",json={"plan":plan}).status_code==200
        assert client.post(base+"/compare",json=dict(plan,scenario_id="x")).status_code==422
        assert repository.current(db,"a")==before and db.query(TwinEvent).count()==1
        repository.accept(db,"a",Event(scenario_id="a",event_id="advance",expected_version=1,time=10,kind="advance"))
        assert client.get(base,params={"version":1}).json()["stale"]
        assert client.get(base.replace("/a/","/missing/")).status_code==404
        db.query(User).one().role="viewer"
        db.commit()
        assert client.get(base).status_code==403


def test_physical_overload_primary_with_entry_headway():
    rule = Separation(resource="R",basis="entry",seconds=10)
    violation, = hits([use("A",0,10),use("B",1,11)],policy=Policy(headways=(rule,)))
    assert violation.kind=="SAME_DIRECTION_OCCUPANCY"
    assert "HEADWAY" in violation.related and violation.headway_deficit==9


def test_tied_clearance_evidence_order():
    rows = [use("A",2,9),use("A",4,9),use("B",10,18)]
    a = hits(rows,resource(headway=3))
    assert [f.evidence[0].start for f in a]==[2,4]
    assert a==hits(rows[::-1],resource(headway=3))


def test_release_then_next_leg():
    s,st = fixture("normal")
    t = s.trains[0]
    st = change(s,st,"release",t.release,t,t.initial_position)
    st = change(s,st,"enter",t.release,t,s.arcs[0].block)
    st = change(s,st,"exit",t.stops[1].arrival,t,s.arcs[0].block)
    rows = [u for u in project(s,st,86400).uses if u.train==t.id and u.source!="historical"]
    assert rows[0].source=="observed" and rows[0].resource==t.stops[1].platform
    assert all(u.resource!=s.arcs[0].block for u in rows)
    assert rows[1].arc==t.route[1]


def test_hypothetical_relocation():
    s,st = fixture()
    block=s.arcs[0].block
    before=detect(s,st,86400)
    # Move first train onto the occupied destination platform later in the day.
    other=next(u for u in before.intervals if u.train!=s.trains[0].id
               and u.resource==s.trains[0].stops[-1].platform and u.start>3000)
    plan=make_plan(s,st,[(block,other.start-900,other.start),(other.resource,other.start,other.start+60)])
    after=detect(s,st,86400,plan)
    delta=compare(before,after)
    assert any(c.resource==other.resource and c.kind=="PLATFORM_CAPACITY"
               and c.conflict_id in delta["changes"]["NEW"] for c in after.conflicts)
    assert any(c.resource==block and c.conflict_id in delta["changes"]["CLEARED"] for c in before.conflicts)

def test_missing_destination_does_not_clear_demand():
    s, state = fixture()
    plan = make_plan(s, state, [(s.arcs[0].block, 38000, 39000)])
    result = detect(s, state, 86400, plan)
    assert any(g.code == "MISSING_PLAN_STOP" and g.train == s.trains[0].id for g in result.coverage)
    assert reconcile(detect(s, state, 86400), result)["UNKNOWN"]
