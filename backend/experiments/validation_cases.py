"""Hand-labelled timetable examples. No search, reservation or dispatch heuristic."""
from app.domain.scenario import Scenario
from app.domain.dispatch_plan import DispatchPlan, Occupation, TrainPlan, Boundary
from app.domain.events import Event
from app.domain.trains import Stop
from app.services.twin.reducer import replay
from app.services.validation.contracts import Crossing, ValidationPolicy, Separation


def use(r,start,end):
    return Occupation(resource_id=r,start=start,end=end)


def fixture(n=1, spacing=40, *, reverse=False, parallel=False, junction=False, capacity=None,
            delay=0, stage=0, disruption=None, loop=False, length=50, headway=2, seed=0,
            incompatible=False, clearance=2, mapping=True, continued="prohibit", can_hold=True):
    resources, arcs, trains, candidates, movements = [], [], [], [], []
    for k in "ABC":
        resources.append(dict(id="P"+k,kind="loop" if loop and k=="B" else "platform",station=k,
                              length_m=100,speed_kmh=36,headway=0,can_hold=can_hold,
                              capacity=capacity if k=="B" and capacity else n))
    if junction:
        resources.append(dict(id="J",kind="junction",station="B",length_m=10,speed_kmh=36,
                              headway=0,capacity=n))
    for i in range(n):
        suffix = str(i) if parallel else ""
        backwards = reverse and i%2
        path = "CBA" if backwards else "ABC"
        direction = "UP" if backwards else "DOWN"
        if parallel or not i:
            for block,left,right in [("X","A","B"),("Y","B","C")]:
                resources.append(dict(id=block+suffix,kind="block",length_m=100,speed_kmh=36,headway=headway))
                for d,x,y in [("DOWN",left,right),("UP",right,left)]:
                    arcs.append(dict(id=x+y+suffix,source=x,target=y,block=block+suffix,direction=d))
        route = tuple(x+y+suffix for x,y in zip(path,path[1:]))
        movements.append(route)
        start = i*spacing
        planned = start+delay
        def stops(at):
            return tuple(Stop(station=x,platform="P"+x,arrival=at+j*15,departure=at+j*15+5)
                         for j,x in enumerate(path))
        key = f"T{i}"
        trains.append(dict(id=key,number=key,name=key,train_class="Express",direction=direction,
                           origin=path[0],destination=path[-1],route=route,stops=stops(start),
                           release=start,initial_delay=0,max_speed_kmh=36,priority_weight=i%4+1,
                           length_m=length,compatible_platforms=("PA","PB","PC"),initial_position="P"+path[0]))
        rows = [use(x.platform,x.arrival,x.departure) for x in stops(planned)]
        for j,b in enumerate("YX" if backwards else "XY"):
            rows.append(use(b+suffix,planned+5+15*j,planned+15+15*j))
        if junction:
            rows.append(use("J",planned+15,planned+18))
        rows.sort(key=lambda x:x.start)
        candidates.append(TrainPlan(train_id=key,status="COMPLETED",selected_route=route,
                                    planned_stops=stops(planned),occupations=rows))
    s = Scenario(config=dict(seed=seed),stations=[dict(id=k,name=k,min_dwell=5) for k in "ABC"],
                 resources=resources,arcs=arcs,trains=trains,disruptions=[disruption] if disruption else [])
    steps = [("initialize",0,None),("release",0,"PA"),("enter",5,"X0" if parallel else "X"),
             ("arrive",15,"PB"),("enter",20,"Y0" if parallel else "Y"),("arrive",30,"PC"),("complete",35,"PC")]
    if stage==-1:
        steps = steps[:2]+[("hold_start",1,"PA")]
    else:
        steps = steps[:stage+1]
    events = tuple(Event(scenario_id="demo",event_id=f"e{i}",kind=k,time=time,expected_version=i,
                         payload=dict(train_id="T0",resource_id=r) if r else None)
                   for i,(k,time,r) in enumerate(steps))
    state = replay(s,events)
    if stage>0:
        c = candidates[0]
        candidates[0] = c.model_copy(update=dict(
            status="ALREADY_COMPLETED" if stage==6 else "COMPLETED",
            selected_route=() if stage==6 else c.selected_route,
            occupations=tuple(x for x in c.occupations if x.end>state.simulation_time),
            planned_stops=tuple(x for x in c.planned_stops if x.departure>state.simulation_time)))
    policy = ValidationPolicy(continued=continued)
    if junction and mapping:
        spec = Crossing(resource="J",duration=3,clearance=clearance,movements=tuple(dict.fromkeys(movements)),
                        incompatible=((movements[0],movements[-1]),) if incompatible else ())
        policy = ValidationPolicy(junctions=(spec,),continued=continued)
    plan = DispatchPlan(scenario_id="demo",fingerprint=s.fingerprint,state_version=state.state_version,
                        snapshot_fingerprint=state.snapshot_fingerprint,algorithm="fixture",generation_status="sample",
                        horizon=86400,trains=candidates)
    return s,state,plan,policy,events,plan.horizon


def edit(case, idx=0, **changes):
    s,state,plan,policy,history,horizon = case
    trains = list(plan.trains)
    trains[idx] = trains[idx].model_copy(update=changes)
    updated = DispatchPlan.model_validate(plan.model_copy(update={"trains":tuple(trains)}).model_dump())
    return s,state,updated,policy,history,horizon


def alter(case, **changes):
    s,state,plan,policy,history,horizon = case
    return s,state,plan.model_copy(update=changes),policy,history,horizon


def window(case, status="IN_PROGRESS", boundary=True):
    s,state,plan,policy,events,_ = case
    c = plan.trains[0]
    held = status!="IN_PROGRESS"
    end = 4 if held else 10
    rows = c.occupations[:1 if held else 2]
    data = edit(case,status=status,occupations=rows,planned_stops=c.planned_stops[:1],
                holds=(use("PA",max(1,rows[0].start),rows[0].end),) if held else (),
                boundary=Boundary(resource_id=rows[-1].resource_id,stop_index=0) if boundary else None)
    return (*alter(data,horizon=end)[:-1],end)


def restriction(kind,start=5,end=10,target="X",**kwargs):
    return dict(id="D",target=target,kind=kind,start=start,end=end,**kwargs)


def unknown_headway(case):
    return (*case[:3],ValidationPolicy(headways=(Separation(resource="X",seconds=None),)),*case[4:])


def examples(offset):
    # Verdict and category are specified without evaluating the candidate.
    one = fixture(delay=offset)
    c = one[2].trains[0]
    rows = c.occupations
    j = fixture(2,0,reverse=True,junction=True,delay=offset)
    yield "single",one,"VALID",None
    yield "passing",j,"VALID",None
    yield "parallel",fixture(3,0,parallel=True,capacity=3,delay=offset),"VALID",None
    yield "threshold",fixture(2,12,delay=offset),"VALID",None
    yield "avoid",fixture(delay=offset,disruption=restriction("maintenance",0,5+offset)),"VALID",None
    yield "held",window(fixture(stage=-1,n=1,seed=offset,headway=2+offset),"HELD"),"VALID",None
    yield "running",fixture(stage=2,n=2,spacing=40+offset),"VALID",None
    yield "boundary",window(one),"VALID",None
    yield "deferred",window(one,"DEFERRED"),"VALID",None
    yield "terminal",fixture(stage=6,n=2,spacing=40+offset),"VALID",None
    yield "overlap",fixture(2,0,delay=offset),"INVALID","capacity"
    yield "opposing",fixture(2,15,reverse=True,delay=offset),"INVALID","capacity"
    yield "separation",fixture(2,11,delay=offset),"INVALID","headway"
    yield "loop",fixture(2,0,parallel=True,loop=True,capacity=1,delay=offset),"INVALID","capacity"
    yield "platform",fixture(2,0,parallel=True,capacity=1,delay=offset),"INVALID","capacity"
    yield "incompatible",fixture(2,0,reverse=True,junction=True,incompatible=True,headway=1,delay=offset),"INVALID","junction"
    yield "missing_junction",edit(j,occupations=tuple(x for x in j[2].trains[0].occupations if x.resource_id!="J")),"INVALID","junction"
    yield "short",edit(one,occupations=(rows[0],use("X",5+offset,14+offset),*rows[2:])),"INVALID","timing"
    yield "dwell",edit(one,occupations=(use("PA",offset,4+offset),*rows[1:])),"INVALID","timing"
    yield "route",edit(one,selected_route=("AB","CB")),"INVALID","route"
    yield "omit",alter(fixture(2,40+offset),trains=(fixture(2,40+offset)[2].trains[0],)),"INVALID","completeness"
    yield "skip",edit(one,occupations=rows[:-2]),"INVALID","completeness"
    yield "wrong_block",edit(one,occupations=(rows[0],use("Y",5+offset,15+offset),*rows[2:])),"INVALID","route"
    yield "unsupported_hold",edit(one,holds=(use("X",6+offset,8+offset),)),"INVALID","holding"
    yield "stale",alter(one,state_version=3),"INVALID","state"
    yield "scope",alter(one,scenario_id="elsewhere"),"INVALID","scenario"
    yield "window",alter(one,horizon=20),"INVALID","horizon"
    yield "history",edit(fixture(stage=2,seed=offset),occupations=rows),"INVALID","occupation"
    for kind in ("track_closure","maintenance","capacity_reduction","speed_limit","weather","platform_unavailable"):
        args = {"capacity_reduction":dict(capacity=0),"speed_limit":dict(speed_kmh=18),
                "weather":dict(runtime_percent=120)}.get(kind,{})
        platform = kind=="platform_unavailable"
        d = restriction(kind,offset+(15 if platform else 5),offset+(18 if platform else 10),"PB" if platform else "X",**args)
        yield kind,fixture(delay=offset,disruption=d),"INVALID","timing" if kind in ("weather","speed_limit") else "disruption"
    yield "mapping",fixture(junction=True,mapping=False,delay=offset),"INDETERMINATE","junction"
    yield "clearance",fixture(2,40,junction=True,clearance=None,delay=offset),"INDETERMINATE","junction"
    yield "threshold_missing",unknown_headway(fixture(2,13,delay=offset)),"INDETERMINATE","headway"
    yield "length",fixture(length=None,delay=offset),"INDETERMINATE","compatibility"
    yield "boundary_missing",window(one,boundary=False),"INDETERMINATE","horizon"
    yield "unknown_release",fixture(stage=-1,n=2,spacing=40+offset),"INDETERMINATE","holding"
    for stage in (1,2,3):
        case = fixture(stage=stage,n=2,spacing=50+offset)
        yield f"journal{stage}",(*case[:4],(),case[-1]),"INDETERMINATE","state"
    yield "continuation",fixture(delay=offset,continued="evidence",disruption=restriction(
        "maintenance",6+offset,9+offset)),"INDETERMINATE","disruption"
