import gzip,json,sys
from pathlib import Path
from time import perf_counter
from concurrent.futures import ProcessPoolExecutor
from experiments.phase8.core import (scenario,sequence,replay,portfolio,Tight,Config,H,
    check_input,solve,validate,extract,assess,encode,save,digest)
from experiments.phase8.runner import axes
from graph_learning.graph import build

ROOT=Path(__file__).parent
def inputs(seed,shift=False):
    d=scenario(seed,shift)
    s=d.scenario
    e=(next(iter(sequence(s,f"graph-{seed}"))),)
    return s,replay(s,e),e,d.policy

def label(g,s,plan):
    blocks={a.id:a.block for a in s.arcs}
    visits={}
    for p in plan.trains:
        rows=[u for u in p.occupations if u.resource_id in blocks.values()]
        if [u.resource_id for u in rows]!=[blocks[a] for a in p.selected_route]:
            raise ValueError("route mismatch")
        visits[p.train_id]=rows
    out=[]
    for q in g["pairs"]:
        a,b,r,i,j=q["key"]
        u,v=visits[g["trains"][a]][i],visits[g["trains"][b]][j]
        if u.resource_id!=v.resource_id or u.resource_id!=g["resources"][r-len(visits)]:
            raise ValueError("resource mismatch")
        y=1 if u.end<=v.start else 0 if v.end<=u.start else None
        out.append([y,u.start,u.end,v.start,v.end])
    return out

def job(spec):
    part,seed=spec
    path=ROOT/part/f"{seed}.json.gz"
    if path.exists():
        return json.loads(gzip.decompress(path.read_bytes()))["meta"]
    start=perf_counter()
    args=inputs(seed,part=="shift")
    s,st,e,p=args
    g=build(*args)
    meta=dict(seed=seed,part=part,family=s.config.family,operational=digest(axes(s)),
        nodes=len(g["x"]),edges=len(g["edges"]),pairs=len(g["pairs"]),labels=0,
        build=perf_counter()-start,verdict="NONE",native="NONE",reason=None)
    demo=[]
    try:
        cfg=Config(horizon=H,seconds=2,deterministic=.01)
        base,plans,best=portfolio(args)
        model=Tight(s,st,p,cfg,check_input(*args,cfg),plans.get(best))
        solver,stats=solve(model,cfg)
        meta.update(stats)
        meta["hint"]=best
        if stats["native"] in ("OPTIMAL","FEASIBLE"):
            plan=extract(model,solver)
            report=validate(s,st,plan,p,e,H)
            meta["verdict"]=report.verdict
            if assess(args,plan,report)["cost"]==stats["objective"] and report.verdict=="VALID":
                demo=label(g,s,plan)
                meta["labels"]=sum(x[0]!=None for x in demo)
                meta["positive"]=sum(x[0]==1 for x in demo)
            else:
                meta["reason"]="validation"
        else:
            meta["reason"]=stats["native"]
    except Exception as exc:
        meta["reason"]=repr(exc)
    meta["seconds"]=perf_counter()-start
    save(path,gzip.compress(encode(dict(meta=meta,graph=g,labels=demo)),mtime=0),True)
    return meta

if __name__=="__main__":
    split={"pilot":[34002,12]} if sys.argv[1]=="pilot" else json.loads((ROOT/"protocol.json").read_text())["splits"]
    with ProcessPoolExecutor(3) as pool:
        rows=[]
        for m in pool.map(job,[(k,i) for k,(a,n) in split.items() for i in range(a,a+n)]):
            rows.append(m)
            if len(rows)%12==0:
                print(len(rows),sum(bool(r["labels"]) for r in rows),m["reason"],m["seconds"])
    save(ROOT/(sys.argv[1]+".json"),rows)
