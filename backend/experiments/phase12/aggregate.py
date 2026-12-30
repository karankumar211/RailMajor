from .common import *
from collections import defaultdict
import csv,io

def cohort(part):
    return [json.loads((ROOT/part/f"{seed}.json").read_bytes()) for seed in seeds(part)]

def compare(rows,k,other="PPO"):
    paired=[(r["results"][k],r["results"][other]) for r in rows
            if r["results"][k]["valid"] and r["results"][other]["valid"]]
    if not paired:return dict(n=0)
    delta=np.array([a["weighted"]-b["weighted"] for a,b in paired],dtype=float)
    ci=np.random.default_rng(1042).choice(delta,(4000,len(delta))).mean(1)
    return dict(n=len(delta),win=int(sum(delta>0)),tie=int(sum(delta==0)),loss=int(sum(delta<0)),
        mean_improvement=delta.mean(),percent=100*delta.mean()/np.mean([a["weighted"] for a,b in paired]),
        ci=np.quantile(ci,[.025,.975]).tolist())

def aggregate(rows):
    result={}
    for k in rows[0]["results"]:
        allrows=[a["results"][k] for a in rows]
        ok=[r for r in allrows if r["valid"]]
        stats=dict(status=Counter(r["status"] for r in allrows),completed=len(ok),attempted=len(rows),
            invalid=sum(r.get("invalid_transitions",0) for r in allrows),
            illegal=sum(r.get("illegal",0) for r in allrows),violations=sum(len(r.get("violations",[])) for r in allrows),
            failures=[a["seed"] for a in rows if not a["results"][k]["valid"]])
        if ok:
            delays=defaultdict(list)
            for r in ok:
                for category,seconds in r["journeys"]:delays[category].append(seconds)
            pooled=[v for a in delays.values() for v in a]
            stats.update({key:np.mean([r[key] for r in ok]) for key in
                ("weighted","total","maximum","holding","throughput","runtime","policy_time")})
            stats.update(median=np.median([r["weighted"] for r in ok]),maximum_train=max(pooled),
                p95=float(np.percentile(pooled,95)),fairness={c:dict(n=len(v),mean=np.mean(v),
                p95=float(np.percentile(v,95))) for c,v in delays.items()})
        result[k]=stats
    return result

if __name__=="__main__":
    stream=io.StringIO()
    writer=csv.writer(stream)
    fields=["attempted","completed","weighted","median","total","maximum_train","p95","holding",
            "throughput","policy_time","runtime","illegal","invalid","violations"]
    writer.writerow(["partition","method",*fields])
    for part in ["test","shift","surprise"]:
        rows=cohort(part)
        for r in rows:
            assert len({v["initial"] for v in r["results"].values() if "initial" in v})==1
            assert r["sha"]==json.loads((ROOT/"selection.json").read_bytes())["chosen"]["sha"]
        methods=aggregate(rows)
        paired={k:compare(rows,k) for k in methods if k!="PPO"}
        if part=="test":paired["reward"]=compare(rows,"total12","weighted12")
        for k,r in methods.items():writer.writerow([part,k,*[r.get(f) for f in fields]])
        save(ROOT/(part+"_summary.json"),dict(methods=methods,paired=paired,
             family={f:aggregate([r for r in rows if r["family"]==f]) for f in sorted({r["family"] for r in rows})}))
        print(part,paired["EDD"])
    save(ROOT/"comparison.csv",stream.getvalue().encode(),True)
