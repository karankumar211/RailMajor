from .teacher import inputs,ROOT,Config,check_input,H,Tight,solve,extract,validate,save,build,replay
from simulation.service import Episode,Settings
from experiments.phase9.runner import shocks
from app.domain.events import Event
import gzip,json

def alternative(row):
    g=row["graph"]
    m=row["meta"]
    args=inputs(m["seed"])
    s,st,e,p=args
    c=Config(horizon=H,seconds=2,deterministic=.2,warm="COLD")
    model=Tight(s,st,p,c,check_input(*args,c),None)
    a,b,r,i,j=g["pairs"][0]["key"]
    def visit(n,k):
        return [u for u in model.rows[g["trains"][n]] if model.r[u.key].kind=="block"][k]
    u,v=visit(a,i),visit(b,j)
    assert u.key==v.key
    if row["labels"][0][0]: u,v=v,u
    model.m.add(u.end<=v.start)
    sol,out=solve(model,c)
    out.update(seed=m["seed"],original=m["objective"],comparable=None)
    if out["objective"] is not None:
        plan=extract(model,sol)
        out["verdict"]=validate(s,st,plan,p,e,H).verdict
        if out["verdict"]=="VALID":
            out["delta"]=out["objective"]-m["objective"]
            out["comparable"]=abs(out["delta"])<=.01*m["objective"]
    return out

if __name__=="__main__":
    rows=[]
    for f in ([] if (ROOT/"ambiguity_analysis.json").exists() else sorted((ROOT/"pilot").glob("*.gz"))):
        rows.append(alternative(json.loads(gzip.decompress(f.read_bytes()))))
    if rows: save(ROOT/"ambiguity_analysis.json",rows)
    print([r["comparable"] for r in rows])
    from simulation.replay import replay
    cases=[]
    for seed in range(34002,34008):
        args=inputs(seed)
        s,_,_,p=args
        episode=Episode(*args,Settings(seed=seed,unexpected=shocks(seed,False))).run()
        events=[]
        seen=set()
        for d in episode["events"]:
            if d["kind"] in ("enter","release") and events and d["kind"] not in seen:
                seen.add(d["kind"])
                cases.append(dict(kind="before "+d["kind"],graph=build(s,replay(s,events),events,p,simulation=True)))
            events.append(Event.model_validate(d))
            if d["time"]>=shocks(seed,False)[0].start and "shock" not in seen:
                seen.add("shock")
                cases.append(dict(kind="shock, unsupported external view",graph=build(s,replay(s,events),events,p,simulation=True)))
    save(ROOT/"intermediate.json.gz",gzip.compress(json.dumps(dict(reason="no rolling teacher",cases=cases)).encode(),mtime=0),True)
    print(len(cases))

