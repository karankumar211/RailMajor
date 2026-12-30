"""Summaries and pairwise comparisons from saved runs only."""
import io,csv,json
from pathlib import Path
from collections import Counter,defaultdict
import numpy as np
from experiments.phase8.core import save
from hybrid.engine import rank,POLICIES,ORDER

ROOT=Path(__file__).parent
def read(key):
    return json.loads((ROOT/(key+".json")).read_bytes())

def pair(x,y):
    d=np.array([a-b for a,b in zip(x,y,strict=True) if a is not None and b is not None])
    if not len(d):return dict(n=0)
    means=np.random.default_rng(42).choice(d,(4000,len(d))).mean(1)
    return dict(n=len(d),delta=float(d.mean()),win=int(sum(d>0)),tie=int(sum(d==0)),
                loss=int(sum(d<0)),ci=np.quantile(means,[.025,.975]).tolist())

def main():
    runs=defaultdict(list)
    winners=Counter()
    diversity=Counter()
    statuses=Counter()
    methods=["EDD","Portfolio","CP","GNN-CP","PPO-CP","Hybrid","GNN","PPO"]
    contrasts=defaultdict(list)
    raw=[]
    matrix=Counter()
    checked=0
    for c in read("manifest")["cases"]:
        seed=c["seed"]
        data=read(f"cases/{seed}")
        res=data["result"]
        r=res["attempts"]
        control=read(f"controls/{seed}")
        checked+=control["revalidated"]
        a=res["options"][0]["source"] if res["options"] else None
        winners[a or "None"]+=1
        diversity[res["distinct"]]+=1
        for name,row in r.items():
            if name in ORDER:statuses[row["verdict"]]+=1
        conv=sum(r[k]["seconds"] for k in POLICIES)
        def top(names):
            return min([r[k]["weighted"] for k in names if r[k]["eligible"]],default=None)
        core=[*POLICIES,"CP"]
        extra=[v["weighted"] for v in control["additional"].values() if v["eligible"]]
        values=dict(EDD=top(["EDD"]),Portfolio=top(POLICIES),Core=top(core),
            FixedControls=top(core+["STATIC-control","EDD-control"]),
            DistinctControls=min([v for v in [top(core),*extra] if v is not None],default=None),
            WithGNN=top(core+["GNN","GNN-CP"]),WithPPO=top(core+["PPO","PPO-CP"]),
            SolverOnly=top(core+["GNN-CP","PPO-CP"]),Hybrid=top(ORDER))
        for k,v in values.items():contrasts[k].append(v)
        for k in methods:
            source={"Portfolio":res["portfolio"],"Hybrid":a}.get(k,k)
            item=r.get(source,{})
            row=dict(seed=seed,family=c["family"],method=k,source=source,eligible=item.get("eligible",False),
                weighted=item.get("weighted"),total=item.get("total"),verdict=item.get("verdict"),
                seconds={"Portfolio":conv,"Hybrid":res["seconds"],"CP":conv+r["CP"]["seconds"],
                    "GNN-CP":r["GNN"]["seconds"]+r["GNN-CP"]["seconds"],
                    "PPO-CP":r["PPO"]["seconds"]+r["PPO-CP"]["seconds"]}.get(k,item.get("seconds")),
                solver=item.get("evidence",{}).get("native"),gap=item.get("evidence",{}).get("relative_gap"))
            raw.append(row.copy())
            row["class"]=defaultdict(list)
            if row["eligible"]:
                for tid,delay in item["delays"].items():row["class"][data["classes"][tid]].append(delay)
            runs[k].append(row)
        matrix["fallback"]+=int(res["fallback"])
        matrix["learned"]+=int(a in ("GNN","PPO","GNN-CP","PPO-CP"))
        matrix["options"]+=len(res["options"])
    summary={}
    for k,rows in runs.items():
        valid=[r for r in rows if r["eligible"]]
        gaps=[v["gap"] for v in valid if v["gap"] is not None]
        by_class=defaultdict(list)
        for v in valid:
            for key,l in v["class"].items():by_class[key].extend(l)
        summary[k]=dict(n=len(rows),available=len(valid),validation=Counter(str(v["verdict"]) for v in rows),
            weighted=np.mean([v["weighted"] for v in valid]) if valid else None,
            total=np.mean([v["total"] for v in valid]) if valid else None,
            runtime=np.mean([v["seconds"] for v in rows if v["seconds"] is not None]),
            median_gap=np.median(gaps) if gaps else None,solver=Counter(v["solver"] or "NA" for v in rows),
            fairness={g:dict(n=len(x),mean=np.mean(x),p95=np.percentile(x,95)) for g,x in by_class.items()},
            family={g:np.mean([v["weighted"] for v in valid if v["family"]==g]) for g in {v["family"] for v in valid}},
            paired=pair([v["weighted"] for v in rows],contrasts["Hybrid"]))
    ablations={k:dict(mean=np.mean([v for v in x if v!=None]),paired=pair(x,contrasts["Hybrid"]))
               for k,x in contrasts.items()}
    save(ROOT/"summary.json",dict(methods=summary,selection=winners,diversity=diversity,counts=matrix,
        revalidated=checked,validation=statuses,ablations=ablations))
    save(ROOT/"contrasts.json",contrasts)
    stream=io.StringIO()
    writer=csv.DictWriter(stream,fieldnames=list(raw[0]))
    writer.writeheader()
    writer.writerows(raw)
    save(ROOT/"comparison.csv",stream.getvalue().encode(),True)
    print(winners,diversity,statuses,checked)
if __name__=="__main__":main()
