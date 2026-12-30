"""Read measured results only. Architecture and decision diagrams describe code."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import StrMethodFormatter
from .aggregate import cohort
from .common import *

colors=["#006c70","#cf583b","#4d5192","#aa7414","#567181"]
plt.rcParams.update({"font.size":11,"axes.spines.top":False,"axes.spines.right":False,
    "text.color":"#142a41","axes.labelcolor":"#142a41","svg.fonttype":"none","svg.hashsalt":"rail12"})
out=ROOT/"charts"
out.mkdir(exist_ok=True)
def read(k):
    return json.loads((ROOT/(k+".json")).read_bytes())

def fig(n,title,subtitle):
    global f,ax,num
    num=n
    f,ax=plt.subplots(figsize=(11,6.4))
    f.subplots_adjust(left=.17,bottom=.16,right=.95,top=.79)
    f.text(.06,.91,title,weight="bold",fontsize=19)
    f.text(.06,.85,subtitle,fontsize=11,color="#456076")
    f.text(.06,.034,f"RAILOPT AI    /    MASKED PPO     +     SYNTHETIC STUDY                                    {n:02d}    /    20",fontsize=9,color=colors[0])
    ax.grid(axis="y",alpha=.16)
    ax.set_axisbelow(True)

def finish():
    for ext in ("png","svg"):f.savefig(out/f"{num:02d}.{ext}",dpi=300)
    plt.close(f)

def diagram(n,title,labels):
    fig(n,title,"Offline simulation and human review only")
    ax.set_position([.04,.12,.92,.66])
    ax.axis("off")
    centers=[(.16,.75),(.5,.75),(.84,.75),(.84,.25),(.5,.25),(.16,.25)]
    for i,((x,y),s) in enumerate(zip(centers,labels)):
        ax.text(x,y,s,ha="center",va="center",fontsize=12,weight="bold",color="white",
                bbox=dict(boxstyle="round,pad=1",fc=colors[i//2],ec="none"))
        if i:
            a,b=centers[i-1]
            dx=np.sign(x-a)*.135
            dy=np.sign(y-b)*.14
            ax.annotate("",(x-dx,y-dy),(a+dx,b+dy),arrowprops=dict(arrowstyle="-|>",color="#284562",lw=2))
    finish()

def bars(n,title,sub,values):
    fig(n,title,sub)
    keys=list(values)
    rect=ax.barh(keys,list(values.values()),color=[colors[1] if k=="PPO" else colors[0] for k in keys])
    ax.invert_yaxis()
    ax.grid(False)
    ax.margins(x=.21)
    ax.bar_label(rect,labels=[f"{x:,.3f}" if x<100 else f"{x:,.0f}" for x in values.values()],padding=6)
    ax.xaxis.set_major_formatter(StrMethodFormatter("{x:,.2f}" if max(values.values())<10 else "{x:,.0f}"))
    finish()

def main():
    diagram(1,"Railway learning environment",["Canonical scenario\n+ initial snapshot","Phase 9 SimPy\nevent loop","Reservation probes\n+ legal action mask","Gymnasium bridge\n+ MaskablePPO","Runtime monitor\n+ plan validator","Read-only proposal\nfor human review"])
    diagram(2,"Decision and verification sequence",["Advance to ready\nrequests","Probe each bundle\non a private ledger","No choice available?\nSimPy advances","Select legal first slot\nthen EDD remainder","Check grant and\naccrue delay","Repeat until terminal\nthen validate"])
    runs={str(i):[read(f"training/weighted{i}/{j}") for j in range(2)] for i in [12,112,212]}
    for n,key,title,unit in [(3,"reward","Episode reward","negative priority-weighted delay / 100,000"),
                              (4,"weighted","Training delay","priority-weighted seconds")]:
        fig(n,title,"Completed training episodes only, in execution order")
        for i,(name,rows) in enumerate(runs.items()):
            y=[r[key] for a in rows for r in a["episodes"]]
            ax.plot(np.arange(1,len(y)+1),y,color=colors[i],label="Seed "+name,lw=1.5)
        ax.legend(ncol=3,fontsize=9)
        ax.set(xlabel="Completed episode",ylabel=unit)
        finish()
    for n in [5,6]:
        fig(n,"Policy and value losses" if n==5 else "Legal-action entropy","Each step on the x axis represents 128 decisions")
        if n==5:
            ax2=ax.twinx()
            ax2.set_ylabel("Value loss, dashed")
        for i,(name,rows) in enumerate(runs.items()):
            y=[v for r in rows for v in r["losses"]]
            x=np.arange(1,len(y)+1)
            ax.plot(x,[v["policy_gradient_loss"] if n==5 else -v["entropy_loss"] for v in y],color=colors[i],label="Seed "+name,marker="o")
            if n==5:ax2.plot(x,[v["value_loss"] for v in y],"--",color=colors[i])
        ax.legend(ncol=3,fontsize=9)
        ax.set(xlabel="Rollout update",ylabel="Policy loss, solid" if n==5 else "Entropy (nats)")
        finish()
    r=read("test_summary")
    m=r["methods"]
    names=["CP","portfolio","EDD","STATIC","PPO","FCFS","DELAY","AGING","random"]
    for n,key,title,unit in [(7,"weighted","Mean weighted delay","priority-weighted seconds"),
        (8,"total","Mean total delay","seconds"),(9,"throughput","Throughput","trains per hour"),
        (10,"runtime","End-to-end runtime","seconds per scenario, portfolio sums five trials")]:
        bars(n,title,"24 locked cases / "+unit,{k:m[k][key] for k in names})
    def group(n,title,subtitle,data):
        fig(n,title,subtitle)
        x=np.arange(len(data))
        for i,k in enumerate(["EDD","PPO"]):
            ax.bar(x+(i-.5)*.34,[v[k] for v in data.values()],.34,color=colors[i],label=k)
        ax.set_xticks(x,list(data),fontsize=10)
        ax.yaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
        ax.legend(ncol=2)
        ax.margins(y=.22)
        finish()
    group(11,"Weighted delay by scenario family","Four locked cases per family / lower is better",
        {k:{p:v[p]["weighted"] for p in ("PPO","EDD")} for k,v in r["family"].items()})
    test=cohort("test")
    fig(12,"Matched EDD and PPO outcomes","Each point is a locked scenario. Below the diagonal favors PPO.")
    for i,k in enumerate(r["family"]):
        vals=[a["results"] for a in test if a["family"]==k]
        ax.scatter([v["EDD"]["weighted"] for v in vals],[v["PPO"]["weighted"] for v in vals],label=k,s=55)
    ax.plot([350000,800000],[350000,800000],"--",color="#555555")
    ax.set(xlabel="EDD weighted delay",ylabel="PPO weighted delay")
    ax.legend(fontsize=9,ncol=2)
    finish()
    bars(13,"Reward ablation","Seed 12 / mean locked weighted delay for each training objective",
         {"Weighted":m["weighted12"]["weighted"],"Total":m["total12"]["weighted"]})
    bars(14,"Illegal proposal rate","Percent of decisions. Unmasked invalid slots were intercepted before execution.",
        {k:100*m[k]["illegal"]/sum(len(v["results"][k]["actions"]) for v in test) for k in ("PPO","no_mask")})
    fig(15,"Full-journey coverage","Locked cohort / failed, stalled and unfinished runs retained in denominator")
    for key in names:
        ax.barh(key,m[key]["completed"],color=colors[0])
        ax.text(m[key]["completed"]+.2,key,f'{m[key]["completed"]} / {m[key]["attempted"]}',va="center")
    ax.set_xlim(0,28)
    finish()
    group(16,"Generalization performance","Mean weighted delay / locked n=24, surprise and shift n=6 each",
        {k:{p:read(k+"_summary")["methods"][p]["weighted"] for p in ("PPO","EDD")} for k in ("test","surprise","shift")})
    group(17,"Delay by train class","Locked cohort / mean arrival delay in seconds",
        {k:{p:m[p]["fairness"][k]["mean"] for p in ("PPO","EDD")} for k in m["PPO"]["fairness"]})
    bars(18,"Variability across training seeds","Mean validation weighted delay / 12 matched scenarios",
        {v["run"]:v["mean"] for v in read("selection")["validation"]})
    fig(19,"Fixed action-space scaling","One offline fixture per point / network and HTTP costs excluded")
    for space in [0,100]:
        vals=[v for v in read("inference")["fixture"] if v["spacing"]==space]
        ax.plot([v["n"] for v in vals],[1000*v["runtime"] for v in vals],marker="o",label="Sparse" if space else "Contended")
    ax.set(xlabel="Trains",ylabel="Full simulated rollout (ms)")
    ax.legend()
    finish()
    fig(20,"PPO improvement over each comparator","Weighted seconds saved / 95% paired scenario bootstrap intervals, positive favors PPO")
    for k in names:
        if k=="PPO":continue
        v=r["paired"][k]
        ax.plot(v["ci"],[k,k],lw=3,color=colors[0])
        ax.scatter(v["mean_improvement"],k,color=colors[1],zorder=4)
    ax.axvline(0,color="#142a41",ls="--")
    finish()
if __name__=="__main__":main()
