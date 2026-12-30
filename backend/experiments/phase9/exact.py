"""Declare reference results before executing. No measured result is an oracle."""
from experiments.optimization_exact import references,simple
from experiments.validation_cases import restriction
from experiments.phase8.core import case
from app.domain.disruptions import Disruption
from app.services.dispatch.calendar import Calendar,Slot
from app.services.dispatch.dispatcher import dispatch
from simulation.monitor import circular
from simulation.reservations import cancel_unused
from .runner import ROOT,Settings,one,Episode,save


def cases():
    for name,a,cost in references():
        yield name,a,Settings(mode="fixed",profile="fixture",solver_seconds=2),(
            "STALLED" if cost is None else "COMPLETED"),cost
    for name,kwargs,settings,status,value in [
        ("solo",{},{},"COMPLETED",0),
        ("admission-boundary",{},{"horizon":5},"HORIZON_LIMITED",None),
        ("mid-block",{},{"horizon":10},"HORIZON_LIMITED",None),
        ("arrival-boundary",{},{"horizon":15},"HORIZON_LIMITED",None),
        ("watchdog",{},{"events":1},"TIMEOUT",None),
        ("historical-completion",{"stage":6},{},"COMPLETED",0),
        ("wrong-length",{"length":101},{},"UNSUPPORTED_INPUT",None),
        ("mapped-crossing",{"junction":True},{},"COMPLETED",0),
        ("replan",{},{"mode":"replan","period":3,"replans":1,"cooldown":0},"COMPLETED",0),
        ("unexpected-block",{},{"stochastic":True,"run_extra":0,"release_extra":0,"dwell_extra":0,
           "unexpected":(Disruption(id="incident",target="X",kind="track_closure",start=7,end=11),)},"COMPLETED",0),
        ("unexpected-speed",{},{"stochastic":True,"run_extra":0,"release_extra":0,"dwell_extra":0,
           "unexpected":(Disruption(id="slow",target="X",kind="speed_limit",speed_kmh=20,start=7,end=11),)},
           "UNSUPPORTED_INPUT",None),
    ]:
        yield name,simple(**kwargs),Settings(profile="fixture",**settings),status,value
    yield "rolling-30042",case(30042),Settings(mode="rolling",horizon=28800),"STALLED",None


def verify():
    rows = []
    for name,a,cfg,status,cost in cases():
        r = one(a,cfg)
        ok = (r["status"]==status and r["metrics"]["weighted"]==cost and r["replay"] and not r["findings"])
        if name=="unexpected-block":
            ok = ok and len(r["exposure"])==1
        if name=="solo":
            ok = ok and r["metrics"]["journeys"][0]["actual"]==30
        if name=="replan":
            ok = ok and len(r["calls"])==2
        if name=="rolling-30042":
            ok = ok and r["reason"]=="FALLBACK_UNAVAILABLE"
        rows.append(dict(name=name,expected=status,expected_cost=cost,actual=r["status"],reason=r["reason"],
            cost=r["metrics"]["weighted"],replay=r["replay"],match=ok))
    return rows


if __name__=="__main__":
    rows = verify()
    save(ROOT/"exact_fixture_results.json",rows)
    print(len(rows),[x for x in rows if not x["match"]])
