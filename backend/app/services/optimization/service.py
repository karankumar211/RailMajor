"""Bounded optimization with revalidated comparison plans. Never applies a schedule."""
from time import perf_counter
import hashlib
import ortools
from ortools.sat.python import cp_model as cp
from app.services.dispatch.dispatcher import dispatch, POLICIES
from app.services.validation.contracts import digest
from app.services.validation.validator import validate
from .contracts import VERSION, Config
from .model import Model, check_input
from .extraction import extract, evidence


def baselines(s,state,events,p,cfg,supplied=None):
    candidates={}
    outcomes={}
    for name in (*POLICIES,"SUPPLIED"):
        if name=="SUPPLIED":
            if not supplied:
                continue
            plan=supplied
        else:
            attempt=dispatch(s,state,events,p,cfg.horizon,name)
            outcomes[name]=dict(status=attempt["status"],diagnostics=attempt["diagnostics"])
            plan=attempt["plan"]
        if plan is None:
            continue
        v=validate(s,state,plan,p,events,cfg.horizon)
        matching=(plan.policy_fingerprint==v.policy_fingerprint and plan.snapshot_fingerprint==v.snapshot_fingerprint)
        outcomes.setdefault(name,{})
        outcomes[name].update(verdict=v.verdict,matching=matching,metrics=v.metrics,record=v.validation_id,
                              candidate=v.candidate_fingerprint)
        if matching and v.verdict=="VALID" and (v.metrics.full_scope or cfg.mode=="rolling"):
            candidates[name]=(plan,v)
    return candidates,outcomes


class First(cp.CpSolverSolutionCallback):
    seconds=None

    def on_solution_callback(self):
        if self.seconds is None:
            self.seconds=self.wall_time


def solve(model,cfg):
    solver=cp.CpSolver()
    params=solver.parameters
    params.max_time_in_seconds=cfg.seconds
    params.max_deterministic_time=cfg.deterministic
    params.num_search_workers=cfg.workers
    params.random_seed=cfg.seed
    params.relative_gap_limit=cfg.relative_gap
    params.absolute_gap_limit=cfg.absolute_gap
    params.cp_model_presolve=False
    params.linearization_level=0
    first=First()
    status=solver.solve(model.m,first)
    native=solver.status_name(status)
    stats=dict(native=native,branches=solver.num_branches,conflicts=solver.num_conflicts,
               wall=solver.wall_time,deterministic=solver.response_proto.deterministic_time,first=first.seconds,
               objective=None,bound=None,absolute_gap=None,relative_gap=None,exact=False)
    if status in (cp.OPTIMAL,cp.FEASIBLE):
        cost=solver.objective_value
        lower=solver.best_objective_bound
        diff=max(0,cost-lower)
        stats.update(objective=cost,bound=lower,absolute_gap=diff,
                     relative_gap=diff/abs(cost) if cost else (0 if diff==0 else None),
                     exact=status==cp.OPTIMAL and diff==0)
    stats["termination"]=("BUDGET_OR_SEARCH_LIMIT" if native in ("UNKNOWN","FEASIBLE") else
                          "GAP_LIMIT" if native=="OPTIMAL" and not stats["exact"] else native)
    if native in ("UNKNOWN","FEASIBLE"):
        stats["termination"]=("TIME_LIMIT" if stats["wall"]>=cfg.seconds*.98 else
                              "DETERMINISTIC_LIMIT" if stats["deterministic"]>=cfg.deterministic*.98
                              else "SEARCH_STOPPED")
    return solver,stats


def optimize(s,state,events,p,cfg:Config,supplied=None,*,cancelled=None):
    start=perf_counter()
    result=dict(model_version=VERSION,solver_version=ortools.__version__,scenario_id=state.scenario_id,
                fingerprint=s.fingerprint,snapshot=state.snapshot_fingerprint,version=state.state_version,
                policy=digest(p.model_dump()),configuration=digest(cfg.model_dump()),config=cfg,
                construction="PENDING",stats=None,plan=None,report=None,baselines={},counts=None,
                hint=None,hint_status="NONE",selected=None,fallback=None,reason=None,eligible=False,
                limitations=("full-journey fixed-route model","rolling CP-SAT unsupported","advisory only"))
    times=result["times"]={}
    if cancelled and cancelled():
        result.update(construction="CANCELLED",reason="CANCELLED")
        return result
    try:
        history=check_input(s,state,events,p,cfg)
    except (ValueError,OverflowError) as exc:
        result.update(construction="INPUT_REJECTED",reason=str(exc))
        return result
    choices,result["baselines"]=baselines(s,state,events,p,cfg,supplied)
    times["preparation"]=perf_counter()-start
    best=min(choices,key=lambda k:(-choices[k][1].metrics.completed,
              choices[k][1].metrics.weighted_delay or 0,k),default=None)
    hint=best if cfg.warm=="BEST" else cfg.warm
    chosen=choices.get(hint)
    if cancelled and cancelled():
        result.update(construction="CANCELLED",reason="CANCELLED")
        return result
    if cfg.mode=="rolling":
        result.update(construction="UNSUPPORTED_MODE",reason="ROLLING_BASELINE_ONLY")
    else:
        clock=perf_counter()
        try:
            model=Model(s,state,p,cfg,history,chosen[0] if chosen else None)
            if chosen:
                probe=cp.CpSolver()
                probe.parameters.max_time_in_seconds=min(.25,cfg.seconds)
                probe.parameters.num_search_workers=1
                probe.parameters.fix_variables_to_their_hinted_value=True
                complete=len(model.m.proto.solution_hint.vars)==len(model.m.proto.variables)
                if complete and probe.solve(model.m) in (cp.FEASIBLE,cp.OPTIMAL) and (
                        probe.objective_value==chosen[1].metrics.weighted_delay):
                    result.update(hint=hint,hint_status="VERIFIED")
                else:
                    model.m.clear_hints()
                    result.update(hint_status="UNVERIFIED_SKIPPED")
            result.update(construction="BUILT",counts=model.counts(),
                          model_hash=hashlib.sha256(model.m.proto.SerializeToString(deterministic=True)).hexdigest())
            times["construction"]=perf_counter()-clock
            if cancelled and cancelled():
                result.update(construction="CANCELLED",reason="CANCELLED")
                return result
            solver,stats=solve(model,cfg)
            result.update(stats=stats,reason=stats["native"])
        except (ValueError,OverflowError,RuntimeError,TypeError) as exc:
            result.update(construction="MODEL_FAILURE",reason=str(exc))
        if result["stats"] and result["stats"]["native"] in ("OPTIMAL","FEASIBLE"):
            try:
                clock=perf_counter()
                plan=extract(model,solver)
                times["extraction"]=perf_counter()-clock
                result["plan"]=plan
                clock=perf_counter()
                v=validate(s,state,plan,p,events,cfg.horizon)
                times["validation"]=perf_counter()-clock
                result["report"]=v
                if v.verdict!="VALID" or not v.metrics.full_scope:
                    result["reason"]="INDEPENDENT_REJECTION"
                elif v.metrics.weighted_delay!=stats["objective"]:
                    result["reason"]="OBJECTIVE_MISMATCH"
                else:
                    result["evidence"]=evidence(s,state,plan,v,choices[best][0] if best else None)
                    delta=v.metrics.weighted_delay-choices[best][1].metrics.weighted_delay if best else None
                    result["delta_vs_best"]=delta
                    if delta is None or delta<=0:
                        result.update(selected="CP-SAT",reason="VALIDATED_RAW")
                    else:
                        result["reason"]="WORSE_THAN_BASELINE"
            except (ValueError,RuntimeError,IndexError,KeyError,OverflowError) as exc:
                result.update(reason="EXTRACTION_FAILURE",error=str(exc))
    if result["selected"] is None and best:
        plan,v=choices[best]
        result.update(selected=best,fallback=dict(plan=plan,report=v,reason=result["reason"]))
    times["total"]=perf_counter()-start
    return result
