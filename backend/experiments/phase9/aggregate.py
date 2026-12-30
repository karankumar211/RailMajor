"""Stream checked jobs into portable summary tables and Parquet."""
import csv
import io
from collections import Counter,defaultdict
from statistics import mean
import numpy as np
from .runner import ROOT,JOBS,SCALE,save,encode,json,manifest,digest,context,simple,sha,read,path,Path
from .correction import corrected,FIX
from .dataset import Sink


def recovery(r,d):
    start = d["time"]
    end = next((x["time"] for x in r["disruptions"] if x["id"]==d["id"] and x["change"]=="end"),None)
    queue = set()
    peak = before = 0
    recovered = None
    affected = set()
    next_grant = None
    for x in r["decisions"]:
        at = x["time"]
        if x["selected"]:
            queue.discard(x["train"])
        else:
            queue.add(x["train"])
        if at<start:
            before = len(queue)
        elif recovered is None:
            if x["selected"] and next_grant is None:
                next_grant = at-start
            if any(b["resource"]==d["target"] for b in x["blocked"]):
                affected.add(x["train"])
            peak = max(peak,len(queue))
            if end is not None and at>=end and x["selected"] and len(queue)<=before:
                recovered = at-start
    return dict(episode=r["id"],**d,detect=0,next_grant=next_grant,growth=max(0,peak-before),
                recovery=recovered,affected=len(affected),censored=recovered is None)


def summary(x,r):
    m = r["metrics"]
    calls = r["calls"]
    elapsed = r["seconds"]
    n = len(r["events"])
    return dict(id=r["id"],seed=x["seed"],family=x["family"],group=x["group"],policy=r["settings"]["policy"],
        mode=r["settings"]["mode"],stochastic=r["settings"]["stochastic"],status=r["status"],reason=r["reason"],
        count=len(m["journeys"]),completed=m["completed"],unfinished=m["unfinished"],events=n,
        planned=r["planned"],weighted=m["weighted"],total=m["total"],holding=m["holding"],
        difference=m["weighted"]-r["planned"] if m["weighted"] is not None and r["planned"] is not None else None,
        throughput=m["throughput"],utilization=m["utilization"],runtime=elapsed,eps=n/elapsed,
        speed=(r["end"]-r["start"])/elapsed,python_peak=r.get("python_peak"),process_peak=r.get("process_peak"),
        decisions=len(r["decisions"]),rejected=sum(not d["selected"] for d in r["decisions"]),
        replans=sum(c["reason"]!="INITIAL" for c in calls),latency=sum(r["latencies"]),
        raw=sum(c["raw"]=="VALID" for c in calls),fallback=sum(bool(c["fallback"]) for c in calls),
        violations=len(r["findings"]),exposures=len(r["exposure"]),replay=r["replay"],final=r["final"],
        signature=r["fingerprint"],cycles=sum(bool(w["cycles"]) for w in r["waits"]))


def lines(k,rows):
    save(ROOT/(k+".jsonl"),b"".join(encode(row)+b"\n" for row in rows),True)


def aggregate():
    uid = digest(json.loads((ROOT/"experiment_manifest.json").read_bytes()))
    new = digest(json.loads((ROOT/"corrected_manifest.json").read_bytes()))
    sink = Sink()
    stats = defaultdict(list)
    fairness = defaultdict(list)
    repeats,scenarios,recoveries,diagnostics,findings = [],[],[],[],[]
    prior = {digest(x["axes"]) for x in json.loads((ROOT.parent/"phase8/scenario_manifest.json").read_bytes())}
    previous = Counter()
    hashes = {}
    from time import sleep,monotonic
    limit = monotonic()+1800
    for n,job in enumerate(sorted(JOBS,key=lambda j:(j[0]=="cp",j[1]%60)),1):
        group,seed = job
        while not path(*job).exists() or (group=="cp" and not (FIX/f"{seed}.json.gz").exists()):
            if monotonic()>limit:
                raise TimeoutError(job)
            sleep(3)
        x = corrected(job,uid,new)
        for f in [path(*job)]+([FIX/f"{seed}.json.gz"] if group=="cp" else []):
            hashes[f.relative_to(ROOT).as_posix()] = sha(f.read_bytes())
        if group=="cp":
            previous.update((r["reason"] or r["status"]) for r in read(*job,uid)["rows"] if r["settings"]["mode"]=="replan")
        if group=="scale":
            size,spacing,gap = SCALE[seed]
            s = simple(n=size,spacing=spacing,headway=gap)[0]
        else:
            s = context(seed,group=="stress")[0]
            assert x["signature"] not in prior
            prior.add(x["signature"])
        scenarios.append({k:x[k] for k in ("group","seed","family","signature","scenario")})
        for r in x["rows"]:
            sink.add(r,s)
            a = summary(x,r)
            stats[group].append(a)
            k = (group,a["mode"],a["policy"],a["stochastic"])
            for t in r["metrics"]["journeys"]:
                fairness[(*k,t["train_class"])].append(t)
            if r.get("repeat"):
                repeats.append(dict(id=r["id"],checks=r["repeat"],signature=r["signature"] if "signature" in r else r["fingerprint"],
                    repeat=r["repeat_id"],dataset_source_match=all(r["repeat"].values())))
            if r["findings"] or r["exposure"] or r["rejected"]:
                findings.append(dict(id=r["id"],findings=r["findings"],exposure=r["exposure"],rejected=r["rejected"]))
            if r["status"]!="COMPLETED" or a["cycles"]:
                diagnostics.append(dict(id=r["id"],status=r["status"],reason=r["reason"],cycles=[w for w in r["waits"] if w["cycles"]]))
            recoveries.extend(recovery(r,d) for d in r["disruptions"] if d["change"]=="start")
        if n%10==0:
            print(n,flush=True)
    counts = sink.finish()
    save(ROOT/"episode_checksums.json",hashes)
    save(ROOT/"scenario_manifest.json",scenarios)
    save(ROOT/"reproducibility_results.json",repeats)
    lines("stress_results",stats["stress"])
    lines("cpsat_execution_results",stats["cp"])
    lines("scalability_results",stats["scale"])
    lines("disruption_results",recoveries)
    lines("deadlock_diagnostics",diagnostics)
    lines("invariant_findings",findings)
    out = io.StringIO()
    writer = csv.writer(out,lineterminator="\n")
    writer.writerow(["group","mode","policy","stochastic","class","n","completed","mean_delay","max_delay","p95","mean_hold",">4h_delay",">4h_hold"])
    for k,rows in sorted(fairness.items()):
        ds = [v["delay"] for v in rows if v["delay"] is not None]
        writer.writerow([*k,len(rows),sum(v["complete"] for v in rows),mean(ds) if ds else None,max(ds,default=None),
                         float(np.percentile(ds,95)) if ds else None,mean(v["holding"] for v in rows),
                         sum(v>14400 for v in ds),sum(v["holding"]>14400 for v in rows)])
    save(ROOT/"fairness_summary.csv",out.getvalue().encode(),True)
    totals = {}
    for group,rows in stats.items():
        totals[group] = dict(n=len(rows),statuses=dict(Counter(r["status"] for r in rows)),
            reasons=dict(Counter(str(r["reason"]) for r in rows)),replay=sum(r["replay"] for r in rows),
            **{k:sum(r[k] for r in rows) for k in ("events","raw","replans","fallback","violations","exposures","runtime")})
    totals.update(datasets=counts,original_replan=dict(previous))
    print(totals)
    save(ROOT/"simulation_summary.json",totals)


if __name__=="__main__":
    aggregate()
