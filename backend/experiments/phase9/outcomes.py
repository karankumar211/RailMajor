"""Matched, complete-roster comparisons and observable delay evidence."""
from collections import Counter,defaultdict
from statistics import mean
import pyarrow.parquet as pq
from .charts import records
from .runner import ROOT,save,encode,POLICIES,json


def compare(rows):
    return dict(attempts=len(rows),completed=sum(r["status"]=="COMPLETED" for r in rows),
        mean_weighted=mean(r["weighted"] for r in rows if r["weighted"] is not None) if any(
        r["weighted"] is not None for r in rows) else None,mean_seconds=mean(r["runtime"] for r in rows),
        latency=sum(r["latency"] for r in rows),raw=sum(r["raw"] for r in rows),
        replans=sum(r["replans"] for r in rows),fallback=sum(r["fallback"] for r in rows))


def main():
    stress = records("stress_results")
    cp = records("cpsat_execution_results")
    scale = records("scalability_results")
    recovery = records("disruption_results")
    ids = {r["id"]:r for r in stress+cp+scale}
    result = dict(stress={name:compare([r for r in stress if r["policy"]==name]) for name in POLICIES},
                  scale={},cp={},recovery={},delay={},paired={})
    for n in (10,20,50,100,200):
        group = [r for r in scale if r["count"]==n]
        result["scale"][n] = dict(**compare(group),events=sum(r["events"] for r in group),
            eps=mean(r["eps"] for r in group),virtual_speed=mean(r["speed"] for r in group),
            process_peak=max(r["process_peak"] for r in group),python_peak=max(r["python_peak"] for r in group))
    for mode in ("online","fixed","replan"):
        cohorts = {}
        for shock in (True,False):
            rows = [r for r in cp if r["mode"]==mode and r["stochastic"]==shock]
            cohorts[shock] = {r["seed"]:r for r in rows}
            result["cp"][f"{mode}-{shock}"] = compare(rows)
        pairs = [(v,cohorts[False][k]) for k,v in cohorts[True].items()
                 if v["weighted"] is not None and cohorts[False][k]["weighted"] is not None]
        result["paired"][mode] = dict(n=len(pairs),additional=mean(x["weighted"]-y["weighted"] for x,y in pairs))
        for compound in (True,False):
            rows = [r for r in recovery if r["unexpected"] and ids[r["episode"]]["mode"]==mode and
                    bool((ids[r["episode"]]["seed"]//6)%2)==compound]
            result["recovery"][f"{mode}-{compound}"] = dict(n=len(rows),censored=sum(r["censored"] for r in rows),
                **{k:mean(r[k] for r in rows if r[k] is not None) if any(r[k] is not None for r in rows) else None
                   for k in ("next_grant","recovery","affected","growth")})
    result["families"] = dict(Counter(r["family"] for r in stress))
    result["wait_evidence"] = {}
    # Duration between a rejected request and the next decision for that train
    # can include several overlapping causes. Keep counts by cause, never sum as delay.
    causes = defaultdict(Counter)
    for batch in pq.ParquetFile(ROOT/"decision.parquet").iter_batches(columns=["episode","selected","blocked"]):
        for eid,ok,raw in zip(*(col.to_pylist() for col in batch.columns)):
            if not ok:
                policy = ids[eid]["policy"]
                for code in {x["code"] for x in json.loads(raw)}:
                    causes[policy][code]+=1
    result["wait_evidence"] = {k:dict(c) for k,c in causes.items()}
    for name in POLICIES:
        rows = [x for x in stress if x["policy"]==name]
        result["delay"][name] = dict(mean_hold=mean(r["holding"] for r in rows),
            mean_total=mean(r["total"] for r in rows),rejections=sum(r["rejected"] for r in rows))
    save(ROOT/"outcomes.json",result)
    print(result["paired"],result["recovery"],result["families"])


if __name__=="__main__":
    main()
