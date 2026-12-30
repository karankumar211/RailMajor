"""Analytical lower bounds with attainable timetables, plus independent order enumeration."""
from itertools import permutations
import json
from pathlib import Path
from app.domain.scenario import Scenario
from app.services.optimization.service import optimize,Config
from app.services.twin.reducer import replay
from .validation_cases import fixture,restriction


def simple(**kw):
    s,st,_,p,h,_=fixture(**kw)
    return s,st,h,p


def changed(args,**kwargs):
    s,_,h,p=args
    other=Scenario.model_validate({**s.model_dump(),**kwargs})
    return other,replay(other,h),h,p


def order_cost(n,spacing,gap):
    # Identical 10 s legs, 5 s dwell, nonbinding station capacity. Mirror first block order on second.
    values=[]
    for order in permutations(range(n)):
        free=0
        delay=0
        for i in order:
            request=i*spacing+5
            entry=max(request,free)
            delay+=(entry-request)*(1+i%4)
            free=entry+10+gap
        values.append(delay)
    return min(values)


def references():
    for n,spacing,gap in [(2,0,0),(2,0,2),(2,4,2),(2,11,2),(2,12,2),(2,13,2),
                          (3,0,2),(3,5,2),(3,10,0),(3,11,2),(3,12,2)]:
        yield f"order-{n}-{spacing}-{gap}",simple(n=n,spacing=spacing,headway=gap),order_cost(n,spacing,gap)
    yield "independent",simple(n=2,spacing=0,parallel=True),0
    yield "opposing",simple(n=2,spacing=0,reverse=True),0
    yield "compatible",simple(n=2,spacing=0,reverse=True,junction=True),0
    # Delay the weight-one train by the required separation, protecting weight two.
    for gap in (0,2,4):
        yield f"junction-{gap}",simple(n=2,spacing=0,parallel=True,junction=True,
                                         incompatible=True,clearance=gap),3+gap
    for cap in (1,2,3):
        yield f"capacity-{cap}",simple(n=3,parallel=True,spacing=0,capacity=cap),{1:20,2:5,3:0}[cap]
    yield "passing_loop",simple(n=2,parallel=True,spacing=0,loop=True,capacity=1),5
    for name,d,value in [
            ("entry",restriction("track_closure",5,8),3),
            ("inside",restriction("maintenance",10,16),11),
            ("touch",restriction("maintenance",15,18),0),
            ("origin",restriction("platform_unavailable",0,6,"PA"),6),
            ("station",restriction("capacity_reduction",15,19,"PB",capacity=0),4),
            ("speed",restriction("speed_limit",7,30,speed_kmh=18),10),
            ("weather",restriction("weather",10,40,runtime_percent=125),3),
            ("wait_weather",restriction("weather",6,8,runtime_percent=200),3),
            ("infeasible",restriction("track_closure",0,86400),None)]:
        yield name,simple(disruption=d),value
    a=simple()
    t=a[0].trains[0]
    yield "initial",changed(a,trains=[t.model_copy(update={"initial_delay":8})],
                          disruptions=[restriction("initial_delay",0,8,"T0")]),8
    yield "overlapping_reductions",changed(a,disruptions=[restriction("maintenance",5,12),
        dict(restriction("capacity_reduction",9,14,capacity=0),id="R")]),9
    yield "compound",changed(a,disruptions=[restriction("speed_limit",10,40,speed_kmh=18),
        dict(restriction("weather",19,40,runtime_percent=125),id="W")]),15
    pb=next(x for x in a[0].resources if x.id=="PB")
    alt=pb.model_copy(update={"id":"L","kind":"loop"})
    yield "alternative",changed(a,resources=(*a[0].resources,alt),
        trains=[t.model_copy(update={"compatible_platforms":(*t.compatible_platforms,"L")})],
        disruptions=[restriction("maintenance",0,86400,"PB")]),0
    yield "historical",simple(n=2,spacing=15,stage=3,headway=7),4
    for stage in (-1,1,2,3,4,5,6):
        yield f"state-{stage}",simple(stage=stage),0


def run():
    rows=[]
    for name,args,expected in references():
        out=optimize(*args,Config(horizon=86400,warm="COLD",seconds=2))
        v=out["report"]
        native=out["stats"] or {}
        actual=v.metrics.weighted_delay if v else None
        match=(native.get("native")=="INFEASIBLE" if expected is None else
               native.get("exact") and v and v.verdict=="VALID" and actual==expected==native["objective"])
        rows.append(dict(name=name,expected=expected,actual=actual,solver=native,match=bool(match),
                         verdict=v.verdict if v else None,reason=out["reason"]))
    return rows


if __name__=="__main__":
    rows=run()
    Path(__file__).with_suffix(".json").write_text(json.dumps(rows,indent=2)+"\n")
    bad=[x for x in rows if not x["match"]]
    print(len(rows),len(bad),bad[:2])
    assert not bad
