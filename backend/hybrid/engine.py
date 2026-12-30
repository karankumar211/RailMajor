"""Full-scope, read-only recommendation tournament."""
from time import perf_counter as clock
from app.domain.scenario import Scenario
from app.domain.dispatch_plan import DispatchPlan
from app.domain.conflicts import Policy
from app.services.conflicts.detector import detect
from app.services.twin.reducer import replay
from app.services.dispatch.dispatcher import dispatch,POLICIES
from app.services.validation.validator import validate
from app.services.validation.contracts import digest
from . import providers

VERSION="hybrid-1"
ORDER=("EDD","STATIC","FCFS","AGING","DELAY","CP","GNN-CP","PPO-CP","GNN","PPO")

def check(args):
    s,st,h,p=args
    if (not h or st.fingerprint!=s.fingerprint or st!=replay(s,h) or
        st.state_version!=len(h) or st.simulation_time>=s.config.horizon or
        all(x.lifecycle=="COMPLETED" for x in st.positions)):
        raise ValueError("Unsupported snapshot")
    Scenario.model_validate(s.model_dump())
    return Policy(headways=p.headways,junctions=tuple(j.model_dump() for j in p.junctions))

def bound(args,plan):
    s,st,h,p=args
    return (plan.scenario_id==st.scenario_id and plan.fingerprint==s.fingerprint
        and plan.state_version==st.state_version and plan.snapshot_fingerprint==st.snapshot_fingerprint
        and plan.horizon==s.config.horizon and plan.policy_fingerprint==digest(p.model_dump()))

def signature(plan):
    return digest(sorted((t.train_id,t.selected_route,
        sorted((o.resource_id,o.start,o.end) for o in t.occupations),
        [(x.station,x.platform,x.arrival,x.departure) for x in t.planned_stops]) for t in plan.trains))

def gate(args,plan):
    s,st,h,p=args
    plan=DispatchPlan.model_validate(plan.model_dump())
    report=validate(s,st,plan,p,h,s.config.horizon)
    m=report.metrics
    reason=None
    if not bound(args,plan):reason="STALE_OR_UNBOUND"
    elif report.verdict!="VALID":reason=report.verdict
    elif (not m.full_scope or m.completed!=len(s.trains) or m.unfinished or m.weighted_delay is None
          or m.total_delay is None or {t.id for t in s.trains}!={r.train_id for r in plan.trains}
          or any(r.status not in ("COMPLETED","ALREADY_COMPLETED") for r in plan.trains)):
        reason="INCOMPLETE"
    return report,reason

def rank(records):
    distinct={}
    for name in ORDER:
        r=records.get(name)
        if r and r["eligible"]:
            distinct.setdefault(r["schedule"],name)
    return sorted(distinct.values(),key=lambda n:records[n]["weighted"])

def recommend(args,learned=True,budget=2.,*,controls=False):
    start=clock()
    s,st,h,p=args
    records,plans,reports,partial={},{},{},{}
    base=dict(advisory=True,approved=False,version=VERSION,scenario=s.fingerprint,
              snapshot=st.snapshot_fingerprint,state_version=st.state_version,
              horizon=s.config.horizon,attempts=records,options=[])
    try:
        policy=check(args)
        conflicts=detect(s,st,s.config.horizon,policy=policy)
    except Exception as exc:
        return dict(base,status="UNSUPPORTED_INPUT",diagnostic=type(exc).__name__,seconds=clock()-start)
    base["conflicts"]=[dict(id=c.conflict_id,kind=c.kind,resource=c.resource,trains=c.train_ids,
                            start=c.start,end=c.end) for c in conflicts.conflicts]
    base["coverage_gaps"]=len(conflicts.coverage)
    try:base["regression"]=providers.forecast(args)
    except Exception:base["regression"]=dict(status="UNAVAILABLE")

    def attempt(name,fn):
        tick=clock()
        row=records[name]=dict(eligible=False,weighted=None,verdict="NOT_ASSESSED")
        try:
            plan,meta=fn()
            row["evidence"]=meta
            if plan is None:
                row["reason"]=meta.get("reason") or meta.get("native") or "UNAVAILABLE"
                return
            report,reason=gate(args,plan)
            row.update(verdict=report.verdict,validation_id=report.validation_id)
            if reason:
                row["reason"]=reason
                if (name in ("GNN","PPO") and bound(args,plan) and
                    any(t.status in ("DEFERRED","IN_PROGRESS","HELD") for t in plan.trains)):
                    partial[name]=plan
                return
            m=report.metrics
            if "native" in meta and (meta["native"] not in ("FEASIBLE","OPTIMAL") or
                                      m.weighted_delay!=meta.get("objective")):
                row["reason"]="SOLVER_MISMATCH"
                return
            delay={a.train:max(0,(a.actual if a.actual is not None else a.proposed)-a.scheduled)
                   for a in m.arrivals}
            row.update(schedule=signature(plan),weighted=m.weighted_delay,total=m.total_delay,
                       throughput=m.throughput_per_hour,delays=delay,eligible=True)
            plans[name],reports[name]=plan,report
        except Exception as exc:
            row.update(eligible=False,reason="PROVIDER_OR_VALIDATION_FAILURE",error=type(exc).__name__)
        finally:row["seconds"]=clock()-tick

    def conventional(name):
        r=dispatch(*args,s.config.horizon,name)
        return r["plan"],dict(status=r["status"])
    for name in POLICIES:attempt(name,lambda:conventional(name))
    conventional_names=rank(records)
    best=next(iter(conventional_names),None)
    base["portfolio"]=best
    def solve(name,hint):
        if hint and hint not in plans and hint not in partial:
            records[name]=dict(eligible=False,reason="NO_HINT",verdict="NOT_ASSESSED",weighted=None,seconds=0.)
            return
        attempt(name,lambda:providers.optimize(args,plans.get(hint,partial.get(hint)),
                    records[hint]["weighted"] if hint else None,budget))
        records[name]["hint_source"]=hint
    solve("CP",best)
    if learned:
        for name,fn in (("GNN",providers.graph_hint),("PPO",providers.ppo_hint)):
            attempt(name,lambda:fn(args))
            solve(name+"-CP",name)
    ranked=rank(records)
    base.update(distinct=len(ranked),valid=len(plans),status="VALIDATED_OPTIONS" if ranked
                else "NO_FEASIBLE_RECOMMENDATION",fallback=bool(ranked and "CP" not in plans and ranked[0] in POLICIES))
    for name in ranked[:3]:
        base["options"].append(describe(args,base,name,plans[name],reports[name]))
    base["seconds"]=clock()-start
    if controls:
        # Evaluation-only arms, never eligible for the operational top three.
        for k in ("EDD","STATIC"):
            solve(k+"-control",k)
    return base

def describe(args,base,name,plan,report):
    s,st,h,p=args
    row=base["attempts"][name]
    edd=base["attempts"]["EDD"]
    delta=edd["weighted"]-row["weighted"] if edd["eligible"] else None
    details=row["evidence"]
    timetable={t.id:t.stops for t in s.trains}
    changes=[]
    for train in plan.trains:
        scheduled={x.station:x for x in timetable[train.train_id]}
        for stop in train.planned_stops:
            old=scheduled[stop.station]
            if old!=stop:
                changes.append(dict(train=train.train_id,station=stop.station,old=old.model_dump(),
                                    proposed=stop.model_dump()))
    affected=sorted({x["train"] for x in changes})
    relevant=[c["id"] for c in base["conflicts"] if set(c["trains"]).intersection(affected)]
    # Compare like-for-like projected conflict categories and train sets.
    remaining=None
    try:
        post=detect(s,st,s.config.horizon,plan,policy=check(args))
        signatures={(c.kind,c.resource,tuple(sorted(c.train_ids))) for c in post.conflicts}
        remaining=[c["id"] for c in base["conflicts"] if c["id"] in relevant and
                   (c["kind"],c["resource"],tuple(sorted(c["trains"]))) in signatures]
    except (ValueError,KeyError,IndexError):
        pass
    evidence=(f"{name} has a complete VALID assessment for {len(plan.trains)} trains. "
              f"{len(changes)} stop changes affect {len(affected)} trains. "
              f"Weighted delay is {row['weighted']} priority-seconds. ")
    if delta is not None:evidence+=f"EDD minus candidate cost is {delta:+d} priority-seconds."
    else:evidence+="No eligible EDD comparison."
    if remaining is not None:
        evidence+=f" {len(relevant)-len(remaining)} related conflict signatures no longer appear in the plan projection."
    return dict(id=digest([VERSION,report.validation_id,name,row["schedule"]]),source=name,plan=plan,
        affected=affected,changes=changes,related_conflicts=relevant,remaining_related=remaining,predicted_delay_seconds=row["delays"],
        weighted=row["weighted"],total=row["total"],improvement_vs_edd=delta,
        throughput_per_hour=row["throughput"],solver_status=details.get("native","NOT_APPLICABLE"),
        relative_gap=details.get("relative_gap"),absolute_gap=details.get("absolute_gap"),
        verdict=report.verdict,validation_id=report.validation_id,snapshot=st.snapshot_fingerprint,
        state_version=st.state_version,seconds=row["seconds"],explanation=evidence,
        uncertainty=base["regression"],limitations="Schedule estimates assume known conditions. Related projected conflicts are not proof of resolution. Human review required.")
