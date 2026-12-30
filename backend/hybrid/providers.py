"""Optional providers never decide eligibility. No external model paths."""
from collections import defaultdict
from app.services.dispatch.dispatcher import Engine,Limits
from app.services.validation.contracts import digest
from app.services.optimization.service import Config,check_input,solve,extract,cp
from experiments.phase8.model import Tight

def forecast(args):
    s,st,events,_=args
    ev=events[-1]
    if ev.kind not in ("enter","depart"):
        return dict(status="ENTRY_SNAPSHOT_REQUIRED")
    from prediction.service import assess
    tid=ev.payload.train_id
    pos=next(x for x in st.positions if x.train_id==tid)
    return assess(s,st,events,tid,pos.stop_index,"EDD","delay")

def graph_hint(args):
    from graph_learning.service import infer,build
    s,st,h,p=args
    response=infer(build(*args),s.config)
    if not response["model"] or response["diagnostic"]:
        return None,dict(reason=response["diagnostic"] or "MODEL_UNAVAILABLE")
    votes=defaultdict(dict)
    ids=response["trains"]
    for q in response["predictions"]:
        if q["abstained"]:continue
        a,b,_,i,j=q["key"]
        u,v=(ids[a],i),(ids[b],j)
        votes[u][v]=1 if q["a_first"] else -1
        votes[v][u]=-votes[u][v]
    meta=dict(model=response["model"],cycles=len(response["cycles"]),
              usable=sum(map(len,votes.values()))//2)
    if not votes:return None,dict(meta,reason="ABSTAINED")
    class Ranked(Engine):
        applied=0
        def order(self,c,now):
            base=super().order(c,now)
            peers=votes.get((c.train.id,c.index),{})
            score=0 if c.running else sum(peers.get((other.train.id,other.index),0)
                for other in self.cursors if not other.done and not other.running and other.request<=now)
            self.applied+=int(score!=0)
            return (base[0],-score,*base[1:])
    engine=Ranked(s,st,h,p,s.config.horizon,"EDD",Limits())
    plan=engine.run()
    if not engine.applied:return None,dict(meta,reason="NO_APPLICABLE_VOTES")
    return plan.model_copy(update=dict(algorithm="GNN-EDD",
        configuration_fingerprint=digest([plan.configuration_fingerprint,meta["model"]]))),meta

def ppo_hint(args):
    from railway_rl.service import propose
    result=propose(args)
    if result.get("method")!="MaskedPPO":
        return None,dict(reason=result.get("fallback_reason") or result.get("diagnostic") or "NO_PPO")
    return result["plan"],dict(model=result["model"])

def optimize(args,hint,cost,budget=2.0):
    s,st,h,p=args
    cfg=Config(horizon=s.config.horizon,workers=1,seed=42,seconds=budget,deterministic=.01,
               warm="BEST" if hint else "COLD")
    model=Tight(s,st,p,cfg,check_input(*args,cfg),hint)
    status="COLD"
    if hint is not None and cost is not None:
        probe=cp.CpSolver()
        probe.parameters.max_time_in_seconds=min(.25,budget)
        probe.parameters.num_search_workers=1
        probe.parameters.fix_variables_to_their_hinted_value=True
        proto=model.m.proto
        if (len(proto.solution_hint.vars)!=len(proto.variables) or
            probe.solve(model.m) not in (cp.OPTIMAL,cp.FEASIBLE) or probe.objective_value!=cost):
            return None,dict(native="HINT_REJECTED")
        status="VERIFIED"
    elif hint is not None:
        # Partial route rows guide a fresh full solve and impose no hard constraints.
        status="PARTIAL_REPAIR"
    solver,stats=solve(model,cfg)
    stats["hint"]=status
    if stats["native"] not in ("OPTIMAL","FEASIBLE"):return None,stats
    return extract(model,solver),stats
