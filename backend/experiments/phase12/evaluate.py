from .common import *
from railway_rl.policy import load_policy
import sys,torch
from hashlib import sha256
from simulation.service import Episode
from experiments.phase11.teacher import Config,H,portfolio,Tight,check_input,solve,extract,validate,assess

torch.set_num_threads(1)
spec=json.loads((ROOT/"protocol.json").read_bytes())
def model(run):
    path=ROOT/"training"/run/f"{spec['segments']-1}.pt"
    meta=json.loads(path.with_suffix(".json").read_bytes())
    return load_policy(path.read_bytes(),meta["sha"]),meta["sha"]

def replay_plan(args,cfg):
    start=perf_counter()
    s,st,h,p=args
    opts=Config(horizon=H,seconds=2,deterministic=.01)
    _,plans,best=portfolio(args)
    m=Tight(s,st,p,opts,check_input(*args,opts),plans.get(best))
    sol,stats=solve(m,opts)
    failure=dict(status=stats["native"],valid=False,solver=stats,unfinished=[t.id for t in s.trains],
                 weighted=None,completed=0,runtime=perf_counter()-start,violations=[],illegal=0)
    if stats["native"] not in ("OPTIMAL","FEASIBLE"):return failure
    plan=extract(m,sol)
    report=validate(s,st,plan,p,h,H)
    if report.verdict!="VALID" or assess(args,plan,report)["cost"]!=stats["objective"]:
        return dict(failure,status="REJECTED",verdict=report.verdict)
    policy_time=perf_counter()-start
    r=Episode(*args,cfg.model_copy(update=dict(mode="fixed"))).run(plan)
    return dict(summary(r),valid=r["status"]=="COMPLETED" and not r["findings"] and
        r["metrics"]["weighted"]==stats["objective"],solver=stats,illegal=0,
        policy_time=policy_time,runtime=perf_counter()-start,invalid_transitions=len(r["rejected"]))

def conventional(args,cfg,name):
    tick=perf_counter()
    class Measured(Episode):
        pass
    # Time only the original ranking function, privately bound to this run.
    from types import FunctionType
    from simulation.service import Engine
    class Timed(Engine):
        def order(self,c,now):
            start=perf_counter()
            key=super().order(c,now)
            measured[0]+=perf_counter()-start
            return key
    measured=[0.]
    Measured.online=FunctionType(Episode.online.__code__,dict(Episode.online.__globals__,Engine=Timed))
    r=Measured(*args,cfg.model_copy(update=dict(policy=name))).run()
    return dict(summary(r),valid=r["status"]=="COMPLETED" and r["validation"]=="VALID"
        and not r["findings"],policy_time=measured[0],runtime=perf_counter()-tick,illegal=0,
        invalid_transitions=len(r["rejected"]))

def validate_run(run):
    policy,h=model(run)
    rows=[]
    for seed in seeds("validation"):
        path=ROOT/"validation"/run/f"{seed}.json"
        if not path.exists():
            save(path,dict(rollout(*factory(seed,{}),policy),seed=seed,sha=h))
        row=json.loads(path.read_bytes())
        assert row["sha"]==h
        rows.append(row)
    costs=[r["weighted"] for r in rows if r["valid"]]
    result=dict(valid=len(costs),mean=float(np.mean(costs)) if costs else None,sha=h,run=run)
    print(result)
    return result

def select():
    rows=[validate_run("weighted"+str(seed)) for seed in spec["seeds"]]
    chosen=min(rows,key=lambda r:(-r["valid"],r["mean"] or float("inf"),int(r["run"][8:])))
    if not chosen["valid"]:raise ValueError("no valid model")
    selection=dict(chosen=chosen,validation=rows,protocol=digest(spec))
    path=ROOT/"selection.json"
    if path.exists() and json.loads(path.read_bytes())!=selection:raise ValueError("selection frozen")
    save(path,selection)
    print("selected",chosen)

def evaluate(part,worker=0,count=1):
    chosen=json.loads((ROOT/"selection.json").read_bytes())["chosen"]
    predict,h=model(chosen["run"])
    assert h==chosen["sha"]
    other,_=model("total12")
    matched,_=model("weighted12")
    for seed in seeds(part)[worker::count]:
        path=ROOT/part/f"{seed}.json"
        if path.exists():
            assert json.loads(path.read_bytes())["sha"]==h
            continue
        args,cfg=factory(seed,{})
        results={}
        for name in spec["portfolio"]:
            results[name]=conventional(args,cfg,name)
        complete=[k for k,r in results.items() if r["valid"]]
        if complete:
            best=min(complete,key=lambda k:results[k]["weighted"])
            results["portfolio"]=dict(results[best],selected=best,
                runtime=sum(r["runtime"] for r in results.values()),
                policy_time=sum(r["policy_time"] for r in results.values()))
        else:
            results["portfolio"]=dict(valid=False,status="NO_VALID_POLICY",weighted=None)
        results["PPO"]=rollout(args,cfg,predict)
        results["random"]=rollout(args,cfg,seed=seed+1000000)
        if part=="test":
            results["no_mask"]=rollout(args,cfg,predict,unmasked=True)
            results["total12"]=rollout(args,cfg,other)
            results["weighted12"]=results["PPO"] if chosen["run"]=="weighted12" else rollout(args,cfg,matched)
            results["CP"]=replay_plan(args,cfg)
        save(path,dict(seed=seed,sha=h,family=args[0].config.family,settings=cfg.model_dump(),results=results))
        print(part,seed,results["PPO"]["weighted"],results["EDD"]["weighted"])

if __name__=="__main__":
    for mode in sys.argv[1:]:
        if mode=="select":select()
        elif mode.startswith("weighted"):validate_run(mode)
        elif "/" in mode:
            part,w,n=mode.split("/")
            evaluate(part,int(w),int(n))
        else:evaluate(mode)

