"""Render measured study tables from the immutable aggregate."""
from .analysis import ROOT, load, save, LABELS

DOCS = ROOT.parents[2]/"docs"


def fmt(n):
    if n is None:
        return "-"
    if isinstance(n,float):
        return f"{n:.5g}"
    return str(n)


def table(header,rows):
    return "\n".join("| "+" | ".join(map(fmt,r))+" |" for r in [header,["---"]*len(header),*rows])+"\n"


def measured(data, fields):
    return table(["Arm","Valid","N",*fields],
                 [[k,v["available"],v["n"],*[v[f]["mean"] for f in fields]] for k,v in data.items()])


def write(name,s):
    save(DOCS/(name+".md"),s.encode(),True)


if __name__=="__main__":
    s = load(ROOT/"statistical_summary.json")
    m = s["metrics"]
    report = """# Controlled optimization study

See [protocol](BENCHMARK_PROTOCOL.md) and [statistical method](STATISTICAL_METHODOLOGY.md). Times are seconds. Costs are weighted seconds. Delay and holding are seconds. Dashes indicate no observations. Averages are conditional on available observations. All primary cases use complete matching rosters of 20 trains.

## Raw, conventional and selected tracks

"""
    report += measured(m,["cost","total_delay","mean_delay","maximum_delay","total_holding","throughput_per_hour"])
    report += "\nPortfolio winner counts "+str(s["portfolio_winners"])+". Reference is v1 BEST. BEST is v2. System includes verified fallback.\n\n"
    report += table(["Arm","Status","Fallback","Mean s","Median","P95","P99"],
        [[k,r["status"],r["fallback"],*[t[f] for f in ("mean","median","p95","p99")]]
         for k,r in m.items() for t in [r["seconds"] if r["seconds"]["n"] else r["raw_seconds"]]])
    report += "\n## BEST paired differences\n\n"
    report += table(["Baseline","Pairs","W/T/L","Mean","Median","Mean %","Median %","Ratio %","Effect","95% CI mean"],
        [[k,v["n"],"/".join(str(v[f]) for f in ("wins","ties","losses")),*[v[f] for f in
          ("difference","median","pct","median_pct","ratio","effect")],list(map(fmt,v["ci"]["difference"]))]
         for k,v in s["paired"].items() if v["n"]])
    report += "\n"+table(["Group","N","vs EDD %","vs Static %","vs Portfolio %","vs Reference %"],
        [[k,v["n"],*[v[f]["pct"] for f in ("EDD","STATIC","Portfolio","Reference")]] for k,v in s["groups"].items()])
    report += "\n## Preregistered directions in the local manifest\n\n"
    report += table(["Test","Pairs","Mean","95% CI mean","Effect","95% CI effect","P","Holm","Supported"],
        [[f"H{i}",r["n"],r["difference"],list(map(fmt,r["ci"]["difference"])),r["effect"],
          list(map(fmt,r["ci"]["effect"])),r["p"],r["adjusted"],r["supported"]] for i,r in enumerate(s["hypotheses"],1)])
    report += "\nH4 uses availability differences. H5 uses bound differences. Other directions use weighted seconds. Intervals are marginal.\n\n## Solver evidence\n\n"
    report += measured({k:m[k] for k in ("Reference","BEST","Cold")},
        ["build","verification","wall","first","reported_bound","lower","relative_gap","certified_gap"])
    report += "\n## Wall sensitivity\n\n"+measured(dict(sorted(s["budgets"].items(),key=lambda x:float(x[0]))),
        ["wall","first","cost","reported_bound","absolute_gap","relative_gap","raw_seconds"])
    report += "\nTrajectories "+str(s["budget_trajectory"])+". Termination by arm "+str({k:v["termination"] for k,v in s["budgets"].items()})+".\n"
    report += "\n## Offline scale\n\nSuffix 0 means contended and 40 means sparse. Memory columns are maximum bytes over three jobs.\n\n"
    report += table(["Size-spacing","Cold valid","Warm valid","Warm status","Variables","Constraints","Build","Search","Total","Python","Process"],
        [[k,v["cold"]["available"],r["available"],r["status"],*[r[f]["mean"] for f in
          ("variables","constraints","build","wall","raw_seconds")],v["python_peak"],v["process_peak"]]
          for k,v in s["scale"].items() for r in [v["warm"]]])
    report += "\n## Other assessments\n\n"
    r = s["rolling"]
    report += f"""At absolute 28800 s, {r['available']} of {r['n']} rolling portfolios produced valid assessments. Missing seeds {s['rolling_failures']}. Totals among available cases include {r['completed']} completions, {r['deferred']} deferred, {r['active']} active, {r['boundaries']} boundary records and {r['unfinished']} unfinished obligations. Mean runtime {r['runtime']['mean']:.3f} s. Full per-category coverage appears in rolling_fallback_results.jsonl.

Repeated-case mismatch counts across 30 per mode {s['repeats']}. Empty maps mean no recorded mismatches.

Formal diversity {s['diversity']}. Separate robustness diversity {s['robustness']}. Cross-cohort matches {s['robust_overlap']}. Robustness raw availability {s['robust']['available']}/60 and mean paired portfolio improvement {fmt(s['robust_pairs']['pct'])} percent.

See [fairness](FAIRNESS_ANALYSIS.md), [warm starts](WARM_START_ABLATION.md), [limitations](RESEARCH_LIMITATIONS.md) and [reproduction](BENCHMARK_REPRODUCIBILITY.md). Machine-readable results and 16 figure pairs are in backend/experiments/phase8.
"""
    write("OPTIMIZATION_BENCHMARK_RESULTS",report)
    write("WARM_START_ABLATION","""# Matched hint ablation

Mean times in seconds. Gain is incumbent cost reduction from that specific validated starting solution. STATIC and EDD pay only their own construction and assessment in raw timing. System selection pays all five. Missing cold costs are undefined.

"""+measured(s["warm"],["hint_time","verification","first","cost","gain_over_hint","reported_bound","relative_gap","raw_seconds"])+
    "\n"+table(["Arm","Native","Probe","Fallback","System seconds"],[[k,r["status"],r["hints"],r["fallback"],r["system_seconds"]["mean"]] for k,r in s["warm"].items()]))
    write("FAIRNESS_ANALYSIS","""# Delay and explicit holding

Thresholds fixed in the manifest are strictly above one and four hours. Values are seconds per train. Waiting uses recorded hold intervals clipped to the future window. It excludes unrecorded off-network release waiting. Finite long delays are not proof of starvation. The complete class tables for all policies are in fairness_summary.csv.

"""+table(["Arm","Class","Metric","N","Mean","Median","P90","P95","Max",">1h",">4h"],
         [[k,c,j,*[r[f] for f in ("n","mean","median","p90","p95","maximum","above3600","above14400")]]
          for k in ("EDD","Portfolio","BEST") for c,v in s["fairness"][k].items() for j,r in v.items()]))
