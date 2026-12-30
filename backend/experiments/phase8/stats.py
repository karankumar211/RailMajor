"""Scenario-paired inference and summaries. Positive differences favour candidate."""
from collections import Counter, defaultdict
from statistics import mean, median
import numpy as np
from scipy.stats import binomtest


def summary(values):
    x = [v for v in values if v is not None]
    if not x:
        return dict(n=0, mean=None, median=None, p90=None, p95=None, p99=None, maximum=None)
    return dict(n=len(x), mean=mean(x), median=median(x), maximum=max(x),
                **dict(zip(("p90","p95","p99"),np.percentile(x,[90,95,99]).tolist())))


def holm(ps):
    out = [None]*len(ps)
    last = 0
    for j,i in enumerate(sorted(range(len(ps)),key=ps.__getitem__)):
        last = min(1,max(last,ps[i]*(len(ps)-j)))
        out[i] = last
    return out


def paired(pairs, reps=4000):
    data = [(x,y) for x,y in pairs if x is not None and y is not None]
    if not data:
        return dict(n=0,p=None)
    b,c = np.asarray(data,dtype=float).T
    d = b-c
    wins,losses = int(sum(d>0)),int(sum(d<0))
    rng = np.random.default_rng(42)
    idx = rng.integers(0,len(d),(reps,len(d)))
    def interval(x):
        x = x[np.isfinite(x)]
        return np.percentile(x,[2.5,97.5]).tolist() if x.size else None
    def ratio(num,den):
        return np.divide(num,den,out=np.full_like(num,np.nan),where=den!=0)
    pct = 100*d[b!=0]/b[b!=0]
    if pct.size:
        pidx = rng.integers(0,pct.size,(reps,pct.size))
    draws = d[idx]
    return dict(n=len(d),wins=wins,ties=len(d)-wins-losses,losses=losses,zero=int(sum(b==0)),
                difference=float(d.mean()),median=float(np.median(d)),
                pct=float(pct.mean()) if pct.size else None,
                median_pct=float(np.median(pct)) if pct.size else None,
                ratio=float(100*d.sum()/b.sum()) if b.sum() else None,
                effect=(wins-losses)/len(d),
                ci=dict(difference=interval(draws.mean(1)),median=interval(np.median(draws,axis=1)),
                        pct=interval(pct[pidx].mean(1)) if pct.size else None,
                        median_pct=interval(np.median(pct[pidx],axis=1)) if pct.size else None,
                        ratio=interval(100*ratio(draws.sum(1),b[idx].sum(1))),
                        effect=interval(np.sign(draws).mean(1))),
                p=binomtest(wins,wins+losses,.5,alternative="greater").pvalue if wins+losses else 1.)


def certified(r):
    return max(r["lower"], r["reported_bound"])


def track(rows):
    valid = [r for r in rows if r["cost"] is not None]
    result = dict(n=len(rows),available=len(valid),fallback=sum(bool(r.get("fallback")) for r in rows),
                  status=dict(Counter(r.get("native",r.get("status")) for r in rows)),
                  verdict=dict(Counter(r["verdict"] for r in rows)),
                  hints=dict(Counter(r.get("probe") for r in rows if "probe" in r)),
                  termination=dict(Counter(r.get("termination") for r in rows if "termination" in r)))
    for k in ("cost","seconds","raw_seconds","system_seconds","hint_time","verification","first",
              "wall","deterministic","build","preflight","validation","extraction","absolute_gap",
              "relative_gap","reported_bound","lower","individual","widths","prep","construction_ms","validation_ms"):
        result[k] = summary(r.get(k) for r in rows)
    for k in ("total_delay","mean_delay","maximum_delay","completed","deferred","total_holding",
              "maximum_holding","throughput_per_hour"):
        result[k] = summary(r["metrics"][k] for r in valid)
    for k in ("variables","constraints","intervals","booleans"):
        result[k] = summary(r["counts"][k] for r in rows if "counts" in r)
    native = [r for r in valid if "lower" in r]
    result["certified"] = summary(certified(r) for r in native)
    result["certified_gap"] = summary(1-certified(r)/r["cost"] for r in native if r["cost"])
    result["gain_over_hint"] = summary(r["hint_cost"]-r["cost"] for r in native if r["hint_cost"] is not None)
    result["utilization"] = summary(mean(r["utilization"].values()) for r in valid)
    result["delays"] = summary(t[1] for r in valid for t in r["trains"])
    return result


def fairness(rows):
    classes = defaultdict(list)
    for row in rows:
        for cls,d,w in row.get("trains",[]):
            classes[cls].append((d,w))
    return {k:{metric:dict(**summary(values),above3600=sum(x>3600 for x in values),
                            above14400=sum(x>14400 for x in values))
               for metric,values in zip(["delay","holding"],zip(*pairs))} for k,pairs in classes.items()}
