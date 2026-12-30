"""Aggregate and plot the saved audit measurements without database access."""
from pathlib import Path
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).parent


def summarize(times):
    return dict(mean=float(np.mean(times)),median=float(np.median(times)),
                p95=float(np.percentile(times,95)),maximum=max(times))


def main():
    r = json.loads((ROOT/"results.json").read_bytes())
    p = r["points"]
    n = [v["n"] for v in p]
    growth = [v["bytes"]-p[0]["bytes"] for v in p]
    summary = dict(serial=summarize(r["append_ms"]),concurrent=summarize(r["parallel_ms"]),
                   requests_per_second=len(r["parallel_ms"])/r["parallel_seconds"],
                   unique_per_second=r["parallel_unique"]/r["parallel_seconds"])
    for i in (-2,-1):
        summary[str(n[i])] = dict(growth=growth[i],bytes_per_event=growth[i]/n[i],
            verify_ms=p[i]["verify_ms"],replay=summarize(p[i]["replay_ms"]))
    print(json.dumps(summary,indent=2))
    (ROOT/"summary.json").write_text(json.dumps(summary,indent=2)+"\n",encoding="ascii")
    dest=ROOT/"charts"
    dest.mkdir(exist_ok=True)
    plt.rcParams.update({"axes.spines.right":False,"axes.spines.top":False,
        "svg.hashsalt":"railopt15","font.size":11})
    for name,title,ylabel in [
        ("latency","Ledger transaction latency","Milliseconds (log scale)"),
        ("verify","Time to verify every chain link","Milliseconds"),
        ("replay","Historical replay including full verification","Milliseconds"),
        ("growth","SQLite allocated storage growth","MiB above migrated schema")]:
        fig,ax=plt.subplots(figsize=(10,5.8))
        fig.subplots_adjust(left=.12,bottom=.19,top=.80)
        fig.text(.07,.92,"RAILOPT   /   15      SYNTHETIC DECISION ARCHIVE",color="#047868")
        fig.text(.07,.845,title,fontsize=18,weight="bold",color="#183550")
        ax.grid(axis="y",alpha=.2)
        ax.set_xlabel("Events committed")
        ax.set_ylabel(ylabel)
        note="Two-train evidence fixture. Last 200 events added with four writers. Local SQLite, one run."
        if name=="latency":
            for key,label,color in [("append_ms","Sequential inserts","#047868"),
                    ("parallel_ms","Four writers with retries","#c46424")]:
                ax.plot(np.arange(1,101),np.percentile(r[key],np.arange(1,101)),label=label,color=color,lw=2)
            ax.legend()
            ax.set_xlabel("Request latency percentile")
            ax.set_yscale("log")
            note="1,000 serial inserts and 400 concurrent requests including 200 duplicates. Excludes HTTP and planning."
        elif name=="replay":
            vals=np.array([v["replay_ms"] for v in p[1:]])
            ax.fill_between(n[1:],vals.min(1),vals.max(1),alpha=.18,color="#047868",label="Range")
            ax.plot(n[1:],np.median(vals,axis=1),"o-",color="#047868",label="Median")
            ax.legend()
            note="First, middle and last record at each size. Includes reconstruction. Excludes network and solver time."
        else:
            y = np.array(growth)/2**20 if name=="growth" else [v["verify_ms"] for v in p]
            ax.plot(n,y,"o-",color="#19648f",lw=2)
            if name=="growth":
                note="Database page count times page size, excluding WAL and SHM. Evidence size varies by scenario."
        fig.text(.07,.045,note,fontsize=9)
        fig.savefig(dest/(name+".png"),dpi=300)
        fig.savefig(dest/(name+".svg"),metadata={"Date":None})
        plt.close(fig)


if __name__=="__main__":
    main()
