"""Fixed paired design. All attempts, including failures, enter the denominators."""
from collections import Counter,defaultdict
from itertools import combinations
from pathlib import Path
from statistics import mean,median,pstdev
from typing import get_args
import json
from app.domain.scenario import Configuration,Family
from app.services.enrichment import derive,generate_scenario
from app.services.dispatch.dispatcher import dispatch,Limits,POLICIES
from app.services.validation.contracts import digest
from app.services.twin.reducer import replay
from .digital_twin_stress import sequence

LIMITS=Limits()


def workload(i):
    family=get_args(Family)[i%6]
    d=derive(generate_scenario(Configuration(seed=10000+i,family=family)))
    s=d.scenario
    mode=(i//6)%4
    events=[]
    for event in sequence(s,f"bench-{i}"):
        events.append(event)
        if event.kind==("initialize","release","initialize","hold_start")[mode]:
            break
    state=replay(s,events)
    return s,state,tuple(events),d.policy,28800 if mode>=2 else s.config.horizon


def assess(args,name):
    s,state,h,p,end=args
    original=(s.canonical(),state.model_dump_json(),repr(h))
    out=dispatch(*args,name,LIMITS)
    report=out["report"]
    plan=out["plan"]
    assert original==(s.canonical(),state.model_dump_json(),repr(h))
    if plan:
        assert report and plan.scenario_id==report.scenario_id==state.scenario_id
        assert plan.snapshot_fingerprint==report.snapshot_fingerprint==state.snapshot_fingerprint
        assert plan.policy_fingerprint==report.policy_fingerprint
    return dict(policy=name,seed=s.config.seed,family=s.config.family,scenario=s.fingerprint,
                snapshot=state.snapshot_fingerprint,version=state.state_version,horizon=end,
                scope="full" if end==s.config.horizon else "rolling",roster=len(s.trains),status=out["status"],
                verdict=report.verdict if report else "WITHHELD",diagnostics=out["diagnostics"],
                issues=dict(Counter(x.code for x in report.violations)) if report else {},
                candidate=report.candidate_fingerprint if report else None,record=report.validation_id if report else None,
                constraints=digest(p.model_dump()),times=out["times_ms"],events=out["events"],
                decisions=len(out["decisions"]),attempts=out["attempts"],rejections=out["rejections"],
                cycles=out["potential_cycles"],fairness=out["fairness"],obligations=out["obligations"],
                metrics=report.metrics.model_dump(exclude={"arrivals"}) if report else None)


def stats(values):
    v=sorted(x for x in values if x is not None)
    return dict(n=len(v),mean=mean(v),median=median(v),std=pstdev(v),p95=v[(95*len(v)-1)//100]) if v else None


def complete(row):
    return row["verdict"]=="VALID" and row["status"]=="COMPLETE" and row["metrics"]["full_scope"]


def summary(rows):
    valid=[x for x in rows if x["verdict"]=="VALID"]
    full=[x for x in rows if complete(x)]
    classes=sorted({k for x in valid for k in x["fairness"]["by_class"]})
    return dict(n=len(rows),status=dict(Counter(x["status"] for x in rows)),
        verdict=dict(Counter(x["verdict"] for x in rows)),validated_complete=len(full),
        completed=sum(x["metrics"]["completed"] for x in valid),requested=sum(x["roster"] for x in rows),
        obligations=sum(len(x["obligations"]) for x in rows),
        metrics={k:stats(x["metrics"][k] for x in full) for k in
                 ("total_delay","weighted_delay","mean_delay","maximum_delay","total_holding","maximum_holding","throughput_per_hour")},
        throughput=stats(x["metrics"]["throughput_per_hour"] for x in valid),
        p95_delay=stats(x["fairness"]["p95"] for x in full),
        by_class={k:{f:stats((x["fairness"]["by_class"][k][f] or {}).get("mean") for x in full)
                     for f in ("wait","delay")} for k in classes},
        utilization=stats(mean(x["fairness"]["utilization"].values()) for x in valid if x["fairness"]["utilization"]),
        times={k:stats(x["times"].get(k) for x in rows) for k in ("construction","validation","total")})


def paired(rows):
    grouped=defaultdict(dict)
    for x in rows:
        if x["scope"]=="full" and complete(x):
            grouped[x["scenario"]][x["policy"]]=x["metrics"]
    common=[v for v in grouped.values() if len(v)==len(POLICIES)]
    data={}
    for metric in ("weighted_delay","total_delay","maximum_delay","total_holding"):
        comparisons={}
        for a,b in combinations(POLICIES,2):
            pairs=[(v[a][metric],v[b][metric]) for v in common]
            diff=[x-y for x,y in pairs]
            comparisons[a+"_vs_"+b]=dict(first_wins=sum(z<0 for z in diff),ties=diff.count(0),
                losses=sum(z>0 for z in diff),difference=stats(diff),absolute=stats(abs(z) for z in diff),
                improvement_over_first_percent=stats(100*(x-y)/x for x,y in pairs if x>0))
        data[metric]=dict(values={k:stats(v[k][metric] for v in common) for k in POLICIES},comparisons=comparisons)
    return dict(common=len(common),metrics=data)


if __name__=="__main__":
    rows=[]
    errors=[]
    for i in range(204):
        args=workload(i)
        for name in POLICIES:
            try:
                row=assess(args,name)
            except Exception as exc:
                errors.append((i,name,repr(exc)))
                row=dict(policy=name,seed=10000+i,family=args[0].config.family,status="FAILED",verdict="WITHHELD",
                         scope="full" if args[-1]==86400 else "rolling",times={},roster=len(args[0].trains),
                         obligations=[t.id for t in args[0].trains])
            rows.append(row)
    groups=defaultdict(list)
    for r in rows:
        for tag in ("all",r["scope"],r["family"],r["family"]+"_"+r["scope"]):
            groups[r["policy"]+"_"+tag].append(r)
    data=dict(generator="corridor-1",profile="research-1",limits=LIMITS.model_dump(),errors=errors,
              summary={k:summary(v) for k,v in groups.items()},paired=paired(rows),rows=rows)
    Path(__file__).with_suffix(".json").write_text(json.dumps(data,separators=(",",":"))+"\n",encoding="utf8")
    print(len(rows),len(errors),errors[:2],data["paired"]["common"])
    for name in POLICIES:
        g=data["summary"][name+"_all"]
        print(name,g["status"],g["verdict"])
    if errors:
        raise SystemExit(1)
