"""Bounded schedule-in-the-loop search on immutable scenario derivatives."""
from time import perf_counter as clock
from app.services.dispatch.dispatcher import dispatch
from app.services.dispatch.calendar import Limit
from app.services.dispatch.dispatcher import Unsupported
from app.services.optimization.contracts import Unsupported as UnsupportedModel
from hybrid.engine import gate
from hybrid.providers import optimize
from .windows import prepare,place,branch,digest,VERSION

METHODS=("fixed","early","low","late","third","two_thirds")
ERRORS=(ValueError,RuntimeError,OverflowError,IndexError,KeyError,Limit,Unsupported,UnsupportedModel)

def schedule(args,budget):
    start=clock()
    best=None
    attempts={}
    for source in ("EDD","STATIC","CP"):
        row=attempts[source]={}
        try:
            if source=="CP":
                candidate,stats=optimize(args,best[0] if best else None,
                    best[1].metrics.weighted_delay if best else None,budget)
                row.update(stats)
            else:
                result=dispatch(*args,args[0].config.horizon,source)
                candidate=result["plan"]
                row["generation"]=result["status"]
            if candidate is None:continue
            report,reason=gate(args,candidate)
            row.update(verdict=report.verdict,reason=reason)
            if reason:continue
            if source=="CP" and (row["native"] not in ("FEASIBLE","OPTIMAL") or
                                 row["objective"]!=report.metrics.weighted_delay):
                row["reason"]="SOLVER_MISMATCH"
                continue
            row["weighted"]=report.metrics.weighted_delay
            if best is None or row["weighted"]<best[1].metrics.weighted_delay:
                best=candidate,report,source
        except ERRORS as exc:
            row["failure"]=type(exc).__name__
    return best,dict(seconds=clock()-start,attempts=attempts)

def summary(best):
    plan,report,source=best
    m=report.metrics
    return dict(weighted=m.weighted_delay,total=m.total_delay,completed=m.completed,
        throughput=m.throughput_per_hour,source=source,verdict=report.verdict,
        validation_id=report.validation_id,policy=report.policy_fingerprint,
        candidate=report.candidate_fingerprint,scenario=report.fingerprint,snapshot=report.snapshot_fingerprint,
        delays={x.train:max(0,(x.actual if x.actual is not None else x.proposed)-x.scheduled) for x in m.arrivals})

def verify_work(requests,windows,derived,plan):
    if not windows or tuple(windows)!=derived.disruptions[-len(windows):]:raise ValueError("MISSING_WORK")
    for r,w in zip(requests,windows,strict=True):
        if (w.id!="mw-"+digest(r.model_dump())[:24] or w.target!=r.resource or
            w.kind!=("maintenance" if r.mode=="closure" else "capacity_reduction") or
            w.capacity!=r.capacity or w.end-w.start!=r.duration or
            w.start<r.earliest or w.end>r.latest or
            (r.fixed_start is not None and w.start!=r.fixed_start)):raise ValueError("WORK_MISMATCH")
        visits=[(t.train_id,u) for t in plan.trains for u in t.occupations
                if u.resource_id==w.target and u.start<w.end and w.start<u.end]
        for point in {w.start,*(u.start for _,u in visits if u.start>=w.start)}:
            if len({k for k,u in visits if u.start<=point<u.end})>(w.capacity or 0):
                raise ValueError("WORK_CAPACITY")

def assess(args,requests,starts,base,budget):
    hypothetical,windows=branch(args,requests,starts)
    best,trace=schedule(hypothetical,budget)
    if not best:return None,trace
    plan,report,source=best
    verify_work(requests,windows,hypothetical[0],plan)
    details=summary(best)
    comparison=summary(base) if base else None
    delta=details["weighted"]-comparison["weighted"] if base else None
    ref={t.train_id:t for t in base[0].trains} if base else {}
    affected=[t.train_id for t in plan.trains if t.train_id in ref and
              (t.occupations!=ref[t.train_id].occupations or t.planned_stops!=ref[t.train_id].planned_stops)]
    work=[dict(request=r.id,resource=w.target,start=w.start,end=w.end,duration=r.duration,mode=r.mode,
         capacity=w.capacity if w.capacity is not None else 0,priority=r.priority,fixed=r.fixed_start is not None,
         restriction=w.id) for r,w in zip(requests,windows)]
    solver=trace["attempts"]["CP"]
    info=f"{len(work)} mandatory intervals retained. {details['completed']} journeys independently assessed VALID."
    if base:info+=f" {len(affected)} changed schedules. Weighted cost change {delta:+d} priority-seconds."
    else:info+=" No validated reference for comparison."
    return dict(details,id=digest([VERSION,report.validation_id,work]),windows=work,plan=plan,
        fulfilled=len(work),roster=len(args[0].trains),affected=affected if base else None,
        additional_weighted=delta,additional_total=details["total"]-comparison["total"] if base else None,
        solver_status=solver.get("native","UNAVAILABLE"),solver_gap=solver.get("relative_gap"),
        selected_gap=solver.get("relative_gap") if source=="CP" else None,
        explanation=info,limitations="Bounded window samples. Solver gaps apply only to the fixed-window train solve. Synthetic advisory only."),trace

def plan_windows(args,program,budget=2.,window_budget=.5):
    start=clock()
    requests=prepare(args,program)
    s,st,_,_=args
    result=dict(advisory=True,authorized=False,version=VERSION,scenario=s.fingerprint,
        snapshot=st.snapshot_fingerprint,state_version=st.state_version,requests=[r.model_dump() for r in requests],
        options=[],search={},reference=None)
    ref,trace=schedule(args,budget)
    result["reference_trace"]=trace
    if ref:result["reference"]=dict(summary(ref),eligible=False)
    cache={}
    valid=[]
    for method in METHODS:
        tick=clock()
        starts,status=place(args,requests,method,ref[0] if ref else None,budget=window_budget)
        row=result["search"][method]=dict(placement=status,starts=starts,eligible=False)
        row["placement_seconds"]=clock()-tick
        if starts is None:continue
        if starts not in cache:
            when=clock()
            try:
                option,attempt=assess(args,requests,starts,ref,budget)
            except ERRORS as exc:
                option,attempt=None,dict(failure=str(exc))
            cache[starts]=option,attempt,clock()-when
            if option:valid.append(option)
        option,attempt,elapsed=cache[starts]
        row.update(trace=attempt,train_seconds=elapsed)
        if option:
            row.update(eligible=True,option={k:v for k,v in option.items() if k!="plan"})
    def score(x):
        return (x["weighted"],sum(w["priority"]*w["start"] for w in x["windows"]),x["id"])
    result["options"]=sorted(valid,key=score)[:3]
    proof=result["search"]["early"]["placement"]=="INFEASIBLE"
    result.update(status="VALIDATED_OPTIONS" if valid else "INFEASIBLE" if proof else "NO_FEASIBLE_OPTION_FOUND",
        proven_infeasible=proof,distinct=len(valid),evaluated=len(cache),seconds=clock()-start)
    return result
