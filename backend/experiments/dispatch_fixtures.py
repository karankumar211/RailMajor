"""Expected outcomes are declared before scheduling. These templates are development data."""
from pathlib import Path
from typing import get_args
import json
from app.domain.scenario import Configuration, Family
from app.services.enrichment import derive,generate_scenario
from app.services.twin.reducer import replay
from app.services.dispatch.dispatcher import dispatch, Limits, POLICIES
from .digital_twin_stress import sequence
from .validation_cases import fixture,restriction,unknown_headway


def cases():
    specs={
        "solo":{}, "separated":dict(n=2), "shared":dict(n=2,spacing=0),
        "opposing":dict(n=2,spacing=0,reverse=True), "independent":dict(n=3,spacing=0,parallel=True),
        "platform_queue":dict(n=2,spacing=0,parallel=True,capacity=1),
        "loop_queue":dict(n=2,spacing=0,parallel=True,capacity=1,loop=True),
        "platform_two":dict(n=3,spacing=0,parallel=True,capacity=2),
        "loop_two":dict(n=3,spacing=0,parallel=True,capacity=2,loop=True),
        "junction_compatible":dict(n=2,spacing=0,reverse=True,junction=True),
        "junction_crossing":dict(n=2,spacing=0,reverse=True,junction=True,incompatible=True),
        "junction_exact":dict(n=2,spacing=5,parallel=True,junction=True,incompatible=True),
        "junction_shared_approach":dict(n=2,spacing=0,junction=True,incompatible=True),
        "headway_boundary":dict(n=2,spacing=12),"headway_wait":dict(n=2,spacing=11),
        "handover":dict(n=2,spacing=10,headway=0),"length_fit":dict(length=100),
        "release":dict(stage=1),"running":dict(stage=2),"middle":dict(stage=3),
        "second_block":dict(stage=4),"destination":dict(stage=5),"terminal":dict(stage=6),
        "held":dict(stage=-1),"partial_roster_completed":dict(stage=6,n=2),
        "maintenance":dict(disruption=restriction("maintenance",7,15)),
        "closure":dict(disruption=restriction("track_closure",5,20)),
        "opening":dict(disruption=restriction("track_closure",0,5)),
        "speed":dict(disruption=restriction("speed_limit",6,12,speed_kmh=18)),
        "weather":dict(disruption=restriction("weather",5,20,runtime_percent=150)),
        "landing_closed":dict(disruption=restriction("platform_unavailable",15,22,"PB")),
        "destination_closed":dict(disruption=restriction("maintenance",31,40,"PC")),
        "reduced":dict(n=2,spacing=0,parallel=True,disruption=restriction("capacity_reduction",15,25,"PB",capacity=1)),
        "active_work":dict(stage=1,disruption=restriction("maintenance",0,9)),
        "no_hold_needed":dict(can_hold=False),
    }
    for name,kwargs in specs.items():
        s,state,_,p,h,end=fixture(**kwargs)
        yield name,(s,state,h,p,end),Limits(),"COMPLETE"
    for family in get_args(Family):
        d=derive(generate_scenario(Configuration(family=family,seed=42)))
        h=(next(sequence(d.scenario,"feasible")),)
        yield "family_"+family,(d.scenario,replay(d.scenario,h),h,d.policy,86400),Limits(),"COMPLETE"
    for name,kwargs in [("length",dict(length=None)),("oversize",dict(length=101)),
                        ("mapping",dict(junction=True,mapping=False)),("clearance",dict(junction=True,clearance=None))]:
        s,state,_,p,h,end=fixture(**kwargs)
        yield name,(s,state,h,p,end),Limits(),"UNSUPPORTED_INPUT"
    s,state,_,p,h,end=fixture(stage=2)
    yield "missing_history",(s,state,(),p,end),Limits(),"UNSUPPORTED_INPUT"
    s,state,_,p,h,end=fixture()
    args=(s,state,h,p,end)
    for label,limit in [("events",Limits(events=1)),("attempts",Limits(attempts=1)),
                        ("iterations",Limits(iterations=1)),("wall",Limits(timeout_ms=0))]:
        yield label,args,limit,"TIMEOUT" if label=="wall" else "STALLED"
    for name,at in [("origin_boundary",3),("block_boundary",9),("stop_boundary",17),("last_boundary",34)]:
        yield name,(*args[:-1],at),Limits(),"HORIZON_LIMITED"
    for name,kwargs in [("cannot_hold",dict(can_hold=False,disruption=restriction("maintenance",5,30))),
                        ("permanent",dict(disruption=restriction("track_closure",0,86400)))]:
        s,state,_,p,h,end=fixture(**kwargs)
        yield name,(s,state,h,p,end),Limits(),"STALLED"


def run():
    results=[]
    for name,args,limits,expected in cases():
        for policy in POLICIES:
            out=dispatch(*args,policy,limits)
            report=out["report"]
            verdict=report.verdict if report else None
            match=expected==out["status"] and (verdict=="VALID" if expected in ("COMPLETE","HORIZON_LIMITED")
                                               else not out["eligible"])
            results.append(dict(name=name,policy=policy,expected=expected,status=out["status"],verdict=verdict,
                                diagnostics=out["diagnostics"],match=match))
    return results


if __name__=="__main__":
    rows=run()
    Path(__file__).with_suffix(".json").write_text(json.dumps(rows,indent=2)+"\n",encoding="utf8")
    bad=[x for x in rows if not x["match"]]
    print(len(rows),len(bad),bad[:3])
    assert not bad
