"""Render only saved numerical evidence."""
from .aggregate import ROOT,read
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
plt.rcParams.update({"svg.fonttype":"none","svg.hashsalt":"hybrid-1","font.size":11,
    "axes.spines.right":False,"axes.spines.top":False,"text.color":"#142940"})
out=ROOT/"charts"
out.mkdir(exist_ok=True)
teal,orange,blue="#096966","#bd4d27","#495c88"
s=read("summary")
methods=["EDD","Portfolio","CP","GNN-CP","PPO-CP","Hybrid"]
m=s["methods"]

def panel(title,note):
    global fig,ax
    fig,ax=plt.subplots(figsize=(10,5.8))
    fig.subplots_adjust(left=.22,right=.96,bottom=.16,top=.79)
    fig.text(.06,.90,title,fontsize=18,weight="bold")
    fig.text(.06,.84,note,color="#425d72")
    fig.text(.06,.04,"RAILOPT AI    /    PHASE 13     +     MATCHED SYNTHETIC COHORT",color=teal,fontsize=9)

def finish(name):
    for ext in ("svg","png"):fig.savefig(out/(name+"."+ext),dpi=300)
    plt.close(fig)

def bars(key,title,note,data):
    panel(title,note)
    b=ax.barh(list(data),list(data.values()),color=[orange if k=="Hybrid" else teal for k in data])
    ax.bar_label(b,labels=[f"{v:,.3f}" if type(v)==float and v<10 else f"{v:,.0f}" for v in data.values()],padding=5)
    ax.invert_yaxis()
    ax.margins(x=.22)
    finish(key)

bars("weighted","Mean priority-weighted delay","Weighted seconds per scenario, lower is better",{k:m[k]["weighted"] for k in methods})
bars("total","Mean total delay","Seconds per roster, lower is better",{k:m[k]["total"] for k in methods})
bars("selection","First-ranked source","Top option in each of 36 cases, ties favor conventional sources",
     {k:s["selection"].get(k,0) for k in ["EDD","STATIC","FCFS","DELAY","AGING","CP","GNN-CP","PPO-CP","GNN","PPO"]})
bars("runtime","Mean time to produce candidates","Seconds including required warm starts, workload differs by method",
     {k:m[k]["runtime"] for k in methods})
a=s["ablations"]
bars("ablation","Incremental benefit over the conventional core","Weighted seconds saved per scenario by expanding the selection pool",
     {k:a["Core"]["mean"]-a[k]["mean"] for k in ["FixedControls","DistinctControls","WithGNN","WithPPO","SolverOnly","Hybrid"]})
bars("validation","Independent validation outcomes","Ten candidates per scenario before deduplication, excluding controls",
     {k:s["validation"].get(k,0) for k in ["VALID","INVALID","INDETERMINATE","NOT_ASSESSED"]})
bars("diversity","Number of distinct eligible schedules","Scenario frequency after deduplicating equivalent train movements",
     {k+" schedules":v for k,v in sorted(s["diversity"].items(),key=lambda x:int(x[0]))})
panel("Mean train delay by service class","Arrival delay in seconds, aggregated across all 36 scenarios")
groups=list(m["Hybrid"]["fairness"])
for i,(k,color) in enumerate(zip(["EDD","CP","Hybrid"],[teal,blue,orange])):
    ax.bar(np.arange(len(groups))+(i-1)*.25,[m[k]["fairness"][g]["mean"] for g in groups],.25,label=k,color=color)
ax.set_xticks(np.arange(len(groups)),groups)
ax.legend(ncol=3)
ax.margins(y=.22)
finish("fairness")
panel("Paired savings from hybrid selection","Comparator minus hybrid, mean and 95% scenario bootstrap interval in weighted seconds")
for k in methods[:-1]:
    v=m[k]["paired"]
    ax.plot(v["ci"],[k,k],lw=3,color=teal)
    ax.scatter(v["delta"],k,color=orange,zorder=3)
ax.axvline(0,color=blue,ls="--")
finish("intervals")
