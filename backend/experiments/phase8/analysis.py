"""Aggregate immutable checkpoints. No rerunning a solver during analysis."""
import csv
import io
from .runner import (ROOT, IDS, SUB, load, verify, checkpoint, save, encode, sha, digest,
                     POLICIES, Counter, mean, os)
from .stats import summary, paired, track, holm, fairness, certified

LABELS = [*POLICIES,"Portfolio","Reference","Cold","BEST","System"]


def views(x):
    base = x["base"]
    spent = sum(v["seconds"] for v in base.values())
    best = base.get(x["best"],dict(cost=None,verdict="NONE"))
    r = x["primary"]
    results = {k:dict(v,seconds=v["seconds"]+x["prep"],construction_ms=v["times_ms"]["construction"],
                      validation_ms=v["times_ms"]["validation"]) for k,v in base.items()}
    results.update(Portfolio=dict(best,seconds=spent+x["prep"]),Reference=x["reference"],
                   Cold=x["cold"],BEST=r,System=dict(best if r["fallback"] else r,
                    seconds=r["system_seconds"],fallback=r["fallback"]))
    return results


def table(name, rows):
    stream = io.StringIO()
    writer = csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    save(ROOT/(name+".csv"),stream.getvalue().encode(),True)


def lines(name, rows):
    save(ROOT/(name+".jsonl"),b"".join(encode(x)+b"\n" for x in rows),True)


def comparison(xs, ref, target="BEST"):
    return paired([(x[ref]["cost"],x[target]["cost"]) for x in xs])


def repeat(x,wall):
    a,b = (x["budgets"][0],x["wall_repeat"]) if wall else (x["primary"],x["repeat"])
    fields = ["scenario","snapshot","policy"]
    flags = {k:x["meta"][k]==v for k,v in zip(fields,x["context2"])}
    flags.update({k:a.get(k)==b.get(k) for k in ("model","objective","native","candidate","record","verdict")})
    return dict(seed=x["meta"]["seed"],matches=flags,available=b["cost"] is not None)


def diversity(rows):
    axes = [r["meta"]["axes"] for r in rows]
    keys = set(map(digest,axes))
    prior = load(ROOT/"prior_semantics.json")
    return dict(n=len(rows), unique=len(keys), overlaps={k:len(keys&set(v)) for k,v in prior.items()},
                distinct={k:len({a[k] for a in axes}) for k in axes[0]},
                states=dict(Counter(e["kind"] for r in rows for e in r["meta"]["events"][-1:])),
                families=dict(Counter(r["meta"]["family"] for r in rows)))


def rolling_summary(rows):
    ok = [r["results"][r["best"]] for r in rows if r["best"]]
    return dict(n=len(rows),available=len(ok),runtime=summary(r["seconds"] for r in rows),
                coverage=dict(Counter(str(c) for row in ok for c in row["coverage"])),
                boundaries=sum(len(r["boundaries"]) for r in ok),
                unfinished=sum(len(r["unfinished"]) for r in ok),
                **{k:sum(r[k] for r in ok) for k in ("completed","deferred","active")})


def aggregate(data):
    xs = [data[i] for i in range(30000,30600)]
    sub = [data[i] for i in SUB]
    robust = [data[i] for i in range(31020,31080)]
    scale = [data[i] for i in range(30)]
    raw = [views(x) for x in xs]
    metrics = {k:track([v[k] for v in raw]) for k in LABELS}
    fair = {k:fairness([v[k] for v in raw]) for k in LABELS}
    pairs = {k:comparison(raw,k) for k in LABELS if k not in ("System","BEST")}
    system = {k:comparison(raw,k,"System") for k in [*POLICIES,"Portfolio"]}
    families = sorted({x["meta"]["family"] for x in xs})
    groups = {}
    for label in families+["initial","intermediate"]:
        group = [v for v,x in zip(raw,xs) if label in (x["meta"]["family"],
                 "initial" if len(x["meta"]["events"])==1 else "intermediate")]
        groups[label] = dict(n=len(group),**{k:comparison(group,k) for k in ("EDD","STATIC","Portfolio","Reference")})
    budgets = {str(t):track(list(rows)) for t,rows in zip([.5,1,2,5,10],zip(*(x["budgets"] for x in sub)))}
    warm = {k:track([x[k] for x in sub]) for k in ("cold","edd","static","primary")}
    h = [pairs[k].copy() for k in ("EDD","STATIC","Portfolio")]
    h += [paired([(int(x["primary"]["cost"] is not None),int(x["cold"]["cost"] is not None)) for x in sub]),
          paired([(certified(x["primary"]),x["reference"]["reported_bound"]) for x in xs]),
          paired([(x["budgets"][0]["cost"],x["budgets"][-1]["cost"]) for x in sub])]
    for r,p in zip(h,holm([1 if r["p"] is None else r["p"] for r in h])):
        r.update(adjusted=p,supported=p<.05 and r.get("difference",0)>0)
    repeats = {k:[repeat(x,w) for x in sub if "repeat" in x] for k,w in [("controlled",False),("wall",True)]}
    scales = {}
    for n in [10,20,50,100,200]:
        for spacing in (0,40):
            small = [x for x in scale if x["workload"][:2]==[n,spacing]]
            scales[f"{n}-{spacing}"] = dict(cold=track([x["cold"] for x in small]),
                warm=track([x["warm"] for x in small]),python_peak=max(x["python_peak"] for x in small),
                process_peak=max(x["process_peak"] or 0 for x in small))
    failures = []
    for i,x in data.items():
        for k,r in [*x.items(),*x["base"].items(),*enumerate(x.get("budgets",[]))]:
            if isinstance(r,dict) and "cost" in r and (r["cost"] is None or r.get("probe")=="REJECTED"):
                failures.append(dict(index=i,track=k,native=r.get("native",r.get("status")),verdict=r["verdict"],
                                     defect=r.get("defect",False),reason=r.get("reason",r.get("termination")),
                                     probe=r.get("probe")))
    result = dict(metrics=metrics,fairness=fair,paired=pairs,system=system,groups=groups,
                  budgets=budgets,warm=warm,hypotheses=h,scale=scales,diversity=diversity(xs),
                  defects=sum(r["defect"] for r in failures),robustness=diversity(robust),
                  robust_overlap=len({digest(r["meta"]["axes"]) for r in xs}&{digest(r["meta"]["axes"]) for r in robust}),
                  robust=track([x["primary"] for x in robust]),rolling=rolling_summary([x["rolling"] for x in sub]),
                  prep=summary(x["prep"] for x in xs),elapsed=sum(x["elapsed"] for x in data.values()),
                  repeats={k:dict(Counter(key for r in rows for key,v in r["matches"].items() if not v))
                           for k,rows in repeats.items()})
    def train_quantiles(row):
        if not row.get("trains"):
            return {}
        return summary(t[1] for t in row["trains"])
    lines("train_quantiles", [dict(seed=x["meta"]["seed"],tracks={k:train_quantiles(row)
                              for k,row in v.items()}) for x,v in zip(xs,raw)])
    result["budget_pairs"] = {str(t):paired([(x["budgets"][0]["cost"],x["budgets"][j]["cost"])
                               for x in sub]) for j,t in enumerate([.5,1,2,5,10]) if j}
    result["warm_pairs"] = {k:paired([(x[k]["cost"],x["primary"]["cost"]) for x in sub])
                            for k in ("edd","static","cold")}
    result["portfolio_winners"] = dict(Counter(x["best"] for x in xs))
    result["robust_pairs"] = paired([(x["base"][x["best"]]["cost"] if x["best"] else None,
                                      x["primary"]["cost"]) for x in robust])
    result["rolling_failures"] = [x["meta"]["seed"] for x in sub if not x["rolling"]["best"]]
    result["budget_trajectory"] = dict(Counter("missing" if None in costs else
        "worsened_step" if any(b>a for a,b in zip(costs,costs[1:])) else
        "flat" if len(set(costs))==1 else "nonincreasing" for x in sub
        for costs in [[r["cost"] for r in x["budgets"]]]))
    save(ROOT/"statistical_summary.json",result)
    save(ROOT/"scenario_manifest.json",[x["meta"] for x in xs+robust])
    save(ROOT/"reproducibility_results.json",repeats)
    lines("formal_results",xs)
    lines("robustness",robust)
    lines("experiment_failures",failures)
    lines("scalability_results",scale)
    lines("rolling_fallback_results",[dict(seed=x["meta"]["seed"],**x["rolling"]) for x in sub])
    lines("budget_sensitivity",[dict(seed=x["meta"]["seed"],**r) for x in sub for r in x["budgets"]])
    lines("warm_start_ablation",[dict(seed=x["meta"]["seed"],**x[k]) for x in sub for k in
                                 ("cold","edd","static","primary")])
    table("metrics_summary",[dict(track=k,n=r["n"],valid=r["available"],fallback=r["fallback"],
        weighted=r["cost"]["mean"],total=r["total_delay"]["mean"],runtime=(r["seconds"] if r["seconds"]["n"]
        else r["raw_seconds"])["mean"],p95=(r["seconds"] if r["seconds"]["n"] else r["raw_seconds"])["p95"])
        for k,r in metrics.items()])
    table("family_summary",[dict(group=k,against=l,**{f:v for f,v in a.items() if f!="ci"})
                            for k,r in groups.items() for l,a in r.items() if l!="n"])
    table("fairness_summary",[dict(track=k,train_class=l,metric=j,**v) for k,r in fair.items()
                              for l,a in r.items() for j,v in a.items()])
    return result


def checksums():
    return {p.relative_to(ROOT).as_posix():sha(p.read_bytes()) for p in ROOT.rglob("*")
            if p.is_file() and p.suffix in (".json",".jsonl",".csv",".svg",".png",".py",".ps1")
            and "checkpoints" not in p.parts and p.name!="artifact_checksums.json"}


if __name__=="__main__":
    uid = verify()
    data = {i:checkpoint(ROOT/"checkpoints"/f"{i}.json",uid,i) for i in IDS}
    assert not any("error" in x for x in data.values())
    print("defects",aggregate(data)["defects"])
    save(ROOT/"artifact_checksums.json",checksums())
