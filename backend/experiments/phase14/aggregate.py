"""Matched comparisons using only stored assessments, including rejected windows."""
from pathlib import Path
import csv,json,io
from collections import Counter,defaultdict
import numpy as np
from experiments.phase8.core import save

ROOT=Path(__file__).parent
METHODS=("reference","fixed","early","low","optimized")
def read(name):
    return json.loads((ROOT/(name+".json")).read_bytes())

def mean(v):
    return float(np.mean(v)) if v else None

def table():
    rows=[]
    for c in read("manifest")["cases"]:
        data=read(f"cases/{c['seed']}")
        r=data["result"]
        assert r["scenario"]==c["scenario"] and sorted(r["requests"],key=lambda x:x["id"])==sorted(c["program"]["requests"],key=lambda x:x["id"])
        for k in METHODS:
            ref=r["reference_trace"]["seconds"]
            window=None
            if k=="reference":
                option=r["reference"]
                seconds=ref
                trace=r["reference_trace"]["attempts"]["CP"]
            else:
                window=(next((n for n,x in r["search"].items() if x.get("option",{}).get("id")==r["options"][0]["id"]),None)
                       if k=="optimized" and r["options"] else k)
                candidate=r["search"].get(window,{})
                option=candidate.get("option")
                seconds=r["seconds"] if k=="optimized" else ref+candidate["placement_seconds"]+candidate.get("train_seconds",0)
                trace=candidate.get("trace",{}).get("attempts",{}).get("CP",{})
            row=dict(seed=c["seed"],family=c["family"],method=k,window=window,
                requests=len(r["requests"]),available=bool(option),runtime=seconds,solver=trace.get("native"),
                gap=trace.get("relative_gap"),fulfilled=0,verdict=None,weighted=None,total=None,additional=None,
                affected=None,throughput=None,completed=None,source=None,classes={})
            if option:
                o=option
                row.update(weighted=o["weighted"],total=o["total"],verdict=o["verdict"],completed=o["completed"],
                   additional=o.get("additional_weighted"),affected=len(o["affected"]) if o.get("affected")!=None else None,
                   throughput=o["throughput"],source=o["source"],fulfilled=o.get("fulfilled",0))
                for tid,v in o["delays"].items():row["classes"].setdefault(data["classes"][tid],[]).append(v)
            rows.append(row)
    return rows

def main():
    rows=table()
    out={}
    optimal={r["seed"]:r for r in rows if r["method"]=="optimized"}
    for k in METHODS:
        allrows=[r for r in rows if r["method"]==k]
        valid=[r for r in allrows if r["available"]]
        record=dict(n=len(allrows),available=len(valid),failures=[r["seed"] for r in allrows if not r["available"]],
            runtime=mean([r["runtime"] for r in allrows]),solver=Counter(str(r["solver"]) for r in allrows),
            sources=Counter(r["source"] for r in valid),requested=sum(r["requests"] for r in allrows),
            fulfilled=sum(r["fulfilled"] for r in valid),trains=sum(r["completed"] for r in valid))
        for field in ["weighted","total","additional","affected","throughput"]:
            record[field]=mean([r[field] for r in valid if r[field]!=None])
        gaps=[r["gap"] for r in valid if r["gap"]!=None]
        record["median_gap"]=float(np.median(gaps)) if gaps else None
        record["family"]={f:mean([r["weighted"] for r in valid if r["family"]==f]) for f in sorted({r["family"] for r in allrows})}
        record["jobs"]={str(n):mean([r["weighted"] for r in valid if r["requests"]==n]) for n in (1,2)}
        record["classes"]={}
        for key in sorted({g for r in valid for g in r["classes"]}):
            x=[v for r in valid for v in r["classes"][key]]
            record["classes"][key]=dict(n=len(x),mean=mean(x),p95=float(np.percentile(x,95)))
        if k not in ("optimized","reference"):
            values=[r for r in valid if optimal[r["seed"]]["available"]]
            delta=np.array([r["weighted"]-optimal[r["seed"]]["weighted"] for r in values])
            if values:
                draws=np.random.default_rng(42).choice(delta,(4000,len(values))).mean(1)
                record["paired"]=dict(mean=delta.mean(),percent=100*delta.mean()/mean([r["weighted"] for r in values]),
                    win=int(sum(delta>0)),tie=int(sum(delta==0)),loss=int(sum(delta<0)),ci=np.quantile(draws,[.025,.975]).tolist())
        out[k]=record
        print(k,record["available"],record["weighted"],record["total"],record["runtime"])
    save(ROOT/"summary.json",out)
    stream=io.StringIO()
    writer=csv.DictWriter(stream,fieldnames=[k for k in rows[0] if k!="classes"],extrasaction="ignore")
    writer.writeheader()
    writer.writerows(rows)
    save(ROOT/"comparison.csv",stream.getvalue().encode(),True)
    save(ROOT/"challenges.json",{k:dict(status=r["status"],proof=r["proven_infeasible"],options=len(r["options"]))
        for k in ("existing_conflict","work_conflict","reduced") for r in [read(k)["result"]]})
if __name__=="__main__":main()
