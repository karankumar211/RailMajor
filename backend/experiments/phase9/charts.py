"""Phase 9 figures use only recorded outcomes."""
import csv
from collections import Counter
from statistics import mean
import numpy as np
import pyarrow.parquet as pq
from experiments.phase8.charts import layout,svg
from .runner import ROOT,POLICIES,json,save,gzip,path


def records(name):
    return [json.loads(x) for x in (ROOT/(name+".jsonl")).read_bytes().splitlines()]


def charts():
    stress = records("stress_results")
    cp = records("cpsat_execution_results")
    scale = records("scalability_results")
    online = {r["id"] for r in stress+cp if r["mode"]=="online"}
    recovery = [x for x in records("disruption_results") if x["episode"] in online]
    data = json.loads((ROOT/"dataset_manifest.json").read_bytes())
    def render(n,title,unit,values):
        p = layout(n,title,unit,values)
        panels.append(p)
        return p
    panels = []
    vals = {}
    for label,mode in [("Fixed","fixed"),("Replanned","replan")]:
        rows = [r for r in cp if r["mode"]==mode and r["difference"] is not None]
        for k in ("planned","weighted"):
            vals[f"{label} {k} ({len(rows)})"] = mean(r[k] for r in rows)
    render(1,"Initial plan and simulated outcome","mean weighted seconds on complete pairs",vals)
    render(2,"Realized delay by dispatch policy","mean weighted seconds on completed episodes",
        {k:mean(r["weighted"] for r in stress if r["policy"]==k and r["weighted"] is not None) for k in POLICIES})
    arms = {"Conventional stress":stress,"Scale":scale}
    for mode in ("online","fixed","replan"):
        for shock in [False,True]:
            arms[mode+(" unexpected" if shock else " known")] = [r for r in cp if r["stochastic"]==shock and r["mode"]==mode]
    render(3,"Episode completion","percent of attempts by cohort",
           {k:100*mean(r["status"]=="COMPLETED" for r in v) for k,v in arms.items()})
    sample = json.loads(gzip.decompress(path("stress",32040).read_bytes()))["rows"][2]
    train = sample["metrics"]["journeys"][0]
    render(4,"Arrival delay along a journey",f"seconds / seed 32040 / EDD / {train['train']}",
           {f"Stop {i}":d for i,d in enumerate(train["trajectory"]) if d is not None})
    render(5,"Observed queue recovery","seconds from reveal / uncensored online decisions only",
        {k:mean(x["recovery"] for x in recovery if x["kind"]==k and x["recovery"] is not None)
         for k in sorted({x["kind"] for x in recovery if x["recovery"] is not None})})
    render(6,"Busiest resources","percent of nominal capacity time / EDD / seed 32040",
           {k:100*v for k,v in sorted(sample["metrics"]["utilization"].items(),key=lambda z:-z[1])[:10]})
    intervals = [u for u in sample["uses"] if u["train"]==train["train"]][:12]
    end = max(x["end"] for x in intervals)
    p = render(7,"Simulated occupation timeline","entry to exit, seconds / EDD / seed 32040 / "+train["train"],
               {str(i)+" "+x["key"]:x["end"] for i,x in enumerate(intervals)})
    for bar,u in zip(p["bars"],intervals):
        bar.update(x=335+535*u["start"]/end,width=535*(u["end"]-u["start"])/end,
                   text=str(u["start"])+" - "+str(u["end"]))
    with (ROOT/"fairness_summary.csv").open() as f:
        fair = list(csv.DictReader(f))
    render(8,"Train class delay","mean seconds / conventional EDD",
           {r["class"]:float(r["mean_delay"]) for r in fair if r["group"]=="stress" and r["policy"]=="EDD"})
    values = [b-a for _,a,b in sample["holds"]]
    def hist(values,bins):
        return {f"{a} to {b}":int(v) for a,b,v in zip(bins,bins[1:],np.histogram(values,bins)[0])}
    render(9,"Holding durations","holds by duration in seconds / seed 32040 / EDD",
           hist(values,[0,60,300,900,1800,3600,7200,14400,86400]))
    statuses = Counter(r["status"] for r in stress+cp+scale)
    render(10,"Unfinished episodes","attempts across all cohorts",{k:statuses[k] for k in
           ("STALLED","DEADLOCKED","TIMEOUT","FAILED","UNSUPPORTED_INPUT","HORIZON_LIMITED")})
    render(11,"Optimization and recovery","invocation counts across matched assessments",
           {k:sum(r[k] for r in cp) for k in ("raw","replans","fallback")})
    for n,k in [(12,"runtime"),(13,"eps")]:
        render(n,"Bounded scale experiment",("mean wall seconds" if n==12 else "mean events per wall second")+" / includes timeouts",
            {str(i)+" trains":mean(r[k] for r in scale if r["count"]==i) for i in (10,20,50,100,200)})
    mv = pq.read_table(ROOT/"movement.parquet",columns=["target_runtime","scheduled"])
    delta = np.array(mv["target_runtime"])-np.array(mv["scheduled"])
    render(14,"Running time relative to timetable","completed traversals by difference in seconds",
           hist(delta[np.isfinite(delta)],[-86400,0,5,10,15,20,25,31,60,86400]))
    render(15,"Dataset coverage","records / missing counts refer to movement targets",
           {**data["counts"],"missing target":mv["target_runtime"].null_count})
    for p in panels:
        save(ROOT/"charts"/(p["number"]+".svg"),svg(p),True)
    save(ROOT/"charts/source.json",panels)


if __name__=="__main__":
    charts()
