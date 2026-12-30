"""Isolated Phase 9 adapter. Reorder only ready cursors, preserving underway order."""
from types import FunctionType
from collections import Counter
from simulation.service import Episode,Engine,Settings
from experiments.phase9.runner import shocks
from .select import *
from .teacher import inputs,build
from graph_learning.cycles import cycles

def adapter(graph,p,stats):
    votes={}
    blocked={n for c in cycles(graph,p) for n in c}
    for q,v in zip(graph["pairs"],p):
        i,j,_,a,b=q["key"]
        if max(v,1-v)<.6 or i in blocked or j in blocked:
            stats["abstained"]+=1
            continue
        u,w=(graph["trains"][i],a),(graph["trains"][j],b)
        votes[u,w]=1 if v>.5 else -1
        votes[w,u]=-votes[u,w]
    class Ranked(Engine):
        def order(self,c,now):
            original=super().order(c,now)
            if c.running: return (0,0,*original)
            u=(c.train.id,c.index)
            values=[votes[u,(r.train.id,r.index)] for r in self.cursors if
                    not r.done and not r.running and r.request<=now and (u,(r.train.id,r.index)) in votes]
            stats["ranked" if values else "fallback"]+=1
            return (1,-sum(values),*original)
    class Assisted(Episode):
        online=FunctionType(Episode.online.__code__,dict(Episode.online.__globals__,Engine=Ranked))
    return Assisted

if __name__=="__main__":
    choice=read("selection")
    models={k:restore(choice["models"][k]) for k in (choice["gnn"],"MLP")}
    rows=[]
    for seed in range(35400,35460):
        path=ROOT/"schedule"/f"{seed}.json"
        if path.exists():
            rows.extend(json.loads(path.read_text()))
            continue
        args=inputs(seed)
        graph=build(*args)
        batch=Batch.from_data_list([tensors(graph)])
        group=[]
        for name in [*POLICIES,*models]:
            stats=Counter()
            cls=Episode
            if name in models:
                with t.no_grad():
                    p=t.sigmoid(models[name](batch)/choice["temperatures"][name]).tolist()
                cls=adapter(graph,p,stats)
            cfg=Settings(policy=name if name in POLICIES else "EDD",seed=seed+2000000,
                         stochastic=True,unexpected=shocks(seed,False) if seed%5==0 else (),
                         **(dict(run_extra=120,dwell_extra=45,release_extra=80) if seed%4==0 else {}))
            result=cls(*args,cfg).run()
            group.append(dict(seed=seed,method=name,stats=stats,
                **{k:result[k] for k in ("initial","status","reason","findings","validation","seconds")},
                **{k:result["metrics"][k] for k in ("weighted","total","maximum","holding","throughput","completed")}))
        save(path,group)
        rows.extend(group)
        if seed%6==5: print(seed,len(rows))
    matched=[seed for seed in range(35400,35460) if all(r["weighted"]!=None and not r["findings"]
           and r["status"]=="COMPLETED" for r in rows if r["seed"]==seed)]
    summary={}
    for name in [*POLICIES,*models]:
        sub=[r for r in rows if r["method"]==name]
        summary[name]=dict(status=Counter(r["status"] for r in sub),violations=sum(len(r["findings"]) for r in sub),
           counts=sum((Counter(r["stats"]) for r in sub),Counter()),
           means={k:np.mean([r[k] for r in sub if r["seed"] in matched]) if matched else None
               for k in ("weighted","total","maximum","holding","throughput")})
    print(len(matched),summary["EDD"],summary[choice["gnn"]])
    save(ROOT/"scheduling_experiment.json",dict(matched=matched,summary=summary,rows=rows))
